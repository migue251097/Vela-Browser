import importlib.util
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "restore-account-ui.py"
SPEC = importlib.util.spec_from_file_location("restore_account_ui", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class RestoreSyncSurfacesTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)

        self.write(
            "chrome/android/java/src/org/chromium/chrome/browser/recent_tabs/RecentTabsRowAdapter.java",
            """        // Bare has no sync: no tabs from other devices and no sign-in card. Only what was closed
        // on this device is listed, and an empty page says so.
        boolean recentlyClosedGroupIsOnlyHeader = mRecentlyClosedTabsGroup.getChildrenCount() == 1;
        if (recentlyClosedGroupIsOnlyHeader) {
            addGroup(new EmptyStatePromoGroup());
        }
        legacySyncPromoView.getEmptyStateDescription()
                .setText(R.string.bare_recent_tabs_empty_description);
""",
        )
        self.write(
            "chrome/android/java/src/org/chromium/chrome/browser/tabbed_mode/HistoryItemBuilder.java",
            """                        R.string.menu_recent_tabs,
                        showIcon ? R.drawable.ic_history_24dp : Resources.ID_NULL,
""",
        )
        self.write(
            "chrome/browser/ui/android/strings/android_chrome_strings.grd",
            """      <message name="IDS_RECENT_TABS_NO_TABS_EMPTY_STATE" desc="Text appearing on an empty recent tab page that indicates that recently closed tabs will appear here">
        Tabs you close will be listed here
      </message>
      <message name="IDS_BARE_RECENT_TABS_EMPTY_DESCRIPTION" desc="Text on the empty recently closed page. Bare keeps nothing about tabs on other devices.">
        Only tabs closed on this device are listed. Bare does not sync tabs between devices.
      </message>
      <message name="IDS_RECENT_TABS" desc="Title of the page that shows recently closed tabs. Bare has no sync, so there are no tabs from other devices. [CHAR_LIMIT=20]">
        Recently closed
      </message>
      <message name="IDS_MENU_RECENT_TABS" desc="Menu item for opening the page that shows recently closed tabs. Bare has no sync, so there are no tabs from other devices. [CHAR_LIMIT=27]">
        Recently closed
      </message>
""",
        )
        ignored = (
            'import org.junit.Ignore;\n'
            '    @Ignore("Bare has no sync, so there are no tabs from other devices or sign-in card")\n'
        )
        self.write(
            "chrome/android/junit/src/org/chromium/chrome/browser/recent_tabs/RecentTabsCoordinatorUnitTest.java",
            ignored + "    public void testForeignSessions() {}\n",
        )
        self.write(
            "chrome/android/junit/src/org/chromium/chrome/browser/recent_tabs/RecentTabsPageUnitTest.java",
            ignored + "    public void testForeignSessionsPage() {}\n",
        )

    def tearDown(self):
        self.temp.cleanup()

    def write(self, rel, content):
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")

    def test_restores_cross_device_tabs_and_is_idempotent(self):
        changed = MODULE.restore_sync_surfaces(self.root)

        recent = (
            self.root
            / "chrome/android/java/src/org/chromium/chrome/browser/recent_tabs/RecentTabsRowAdapter.java"
        ).read_text(encoding="utf-8")
        self.assertIn("mRecentTabsManager.getForeignSessions()", recent)
        self.assertIn("R.string.recent_tabs_sign_in_on_other_devices", recent)
        self.assertNotIn("Bare has no sync", recent)

        icon = (
            self.root
            / "chrome/android/java/src/org/chromium/chrome/browser/tabbed_mode/HistoryItemBuilder.java"
        ).read_text(encoding="utf-8")
        self.assertIn("R.drawable.devices_black_24dp", icon)

        strings = (
            self.root / "chrome/browser/ui/android/strings/android_chrome_strings.grd"
        ).read_text(encoding="utf-8")
        self.assertIn("You’ll find your recent tabs here", strings)
        self.assertIn("Recent tabs", strings)
        self.assertNotIn("IDS_BARE_RECENT_TABS_EMPTY_DESCRIPTION", strings)

        for rel in (
            "chrome/android/junit/src/org/chromium/chrome/browser/recent_tabs/RecentTabsCoordinatorUnitTest.java",
            "chrome/android/junit/src/org/chromium/chrome/browser/recent_tabs/RecentTabsPageUnitTest.java",
        ):
            test_source = (self.root / rel).read_text(encoding="utf-8")
            self.assertNotIn("@Ignore", test_source)
            self.assertNotIn("org.junit.Ignore", test_source)

        self.assertEqual(5, len(changed))
        self.assertEqual([], MODULE.restore_sync_surfaces(self.root))


    def test_compact_toolbar_limits_two_total_icons_without_changing_pin_state(self):
        rel = ("chrome/browser/ui/android/toolbar/java/src/org/chromium/chrome/browser/"
               "toolbar/extensions/ExtensionActionListMediator.java")
        source = """        int maxNumberOfItems = Integer.MAX_VALUE;
        if (mAvailableWidthForPinnedActions != null) {
            assert itemWidth > 0;
            maxNumberOfItems = mAvailableWidthForPinnedActions / itemWidth;
        }
        // O(N) for removals/no-ops; O(N^2) for reordering/insertions.
        int currentModelIndex = 0;
"""
        self.write(rel, source)
        self.assertEqual([rel], MODULE.adapt_extension_toolbar(self.root))
        updated = (self.root / rel).read_text(encoding="utf-8")
        self.assertIn("smallestScreenWidthDp", updated)
        self.assertIn("smallestWidthDp < 600", updated)
        self.assertIn("mCanShowPoppedOutAction", updated)
        self.assertIn("allActionIdsSet.contains(mPoppedOutActionId)", updated)
        self.assertIn("maxVisibleExtensions--", updated)
        self.assertIn("Math.min(maxNumberOfItems, maxVisibleExtensions)", updated)
        self.assertNotIn("movePinnedAction", updated)
        self.assertEqual([], MODULE.adapt_extension_toolbar(self.root))
        self.assertEqual(updated, (self.root / rel).read_text(encoding="utf-8"))

    def test_compact_toolbar_migrates_legacy_patch(self):
        rel = ("chrome/browser/ui/android/toolbar/java/src/org/chromium/chrome/browser/"
               "toolbar/extensions/ExtensionActionListMediator.java")
        legacy = """        // Vela: keep room for the address bar on phones. Extra pinned actions remain
        // installed and accessible via the extensions menu; do not alter synced pin state.
        int compactWidthDp = mContext.getResources().getConfiguration().screenWidthDp;
        if (compactWidthDp > 0 && compactWidthDp < 600) {
            maxNumberOfItems = Math.min(maxNumberOfItems, 2);
        }

        // O(N) for removals/no-ops; O(N^2) for reordering/insertions.
        int currentModelIndex = 0;
"""
        self.write(rel, legacy)
        self.assertEqual([rel], MODULE.adapt_extension_toolbar(self.root))
        updated = (self.root / rel).read_text(encoding="utf-8")
        self.assertIn("smallestScreenWidthDp", updated)
        self.assertNotIn("screenWidthDp;", updated)
        self.assertEqual([], MODULE.adapt_extension_toolbar(self.root))



    def test_bottom_home_button_is_enabled_for_existing_profiles_once(self):
        bottom_rel = (
            "chrome/browser/ui/android/bottombar/java/src/org/chromium/chrome/browser/ui/"
            "bottombar/BottomBarConfigUtils.java"
        )
        homepage_rel = (
            "chrome/android/java/src/org/chromium/chrome/browser/homepage/HomepageManager.java"
        )
        self.write(
            bottom_rel,
            """    public static boolean isMinimalLayout() {
        if (sMinimalLayout == null) {
            sMinimalLayout =
                    ChromeSharedPreferences.getInstance()
                            .readBoolean(ChromePreferenceKeys.BARE_MINIMAL_LAYOUT, false);
        }
        return sMinimalLayout;
    }

    public static boolean isBottomBarEnabled(Context context) {
        return isBottomBarEligible(context) && isBottomBarUserEnabled();
    }
""",
        )
        self.write(
            homepage_rel,
            """    private HomepageManager() {
        mSharedPreferencesManager = ChromeSharedPreferences.getInstance();
        mHomepageStateListeners = new ObserverList<>();
""",
        )

        changed = MODULE.ensure_bottom_home_button(self.root)
        self.assertEqual(sorted([bottom_rel, homepage_rel]), changed)

        bottom = (self.root / bottom_rel).read_text(encoding="utf-8")
        self.assertIn("vela_bottom_bar_home_migrated_v1", bottom)
        self.assertIn("ChromePreferenceKeys.BOTTOM_BAR_ENABLED, true", bottom)
        self.assertIn("ChromePreferenceKeys.BARE_MINIMAL_LAYOUT, false", bottom)
        self.assertIn("Run before caching the layout", bottom)

        homepage = (self.root / homepage_rel).read_text(encoding="utf-8")
        self.assertIn("vela_home_button_migrated_v1", homepage)
        self.assertIn("ChromePreferenceKeys.HOMEPAGE_ENABLED, true", homepage)

        self.assertEqual([], MODULE.ensure_bottom_home_button(self.root))

    def test_resolved_mobile_bar_places_home_if_missing(self):
        rel = (
            "chrome/browser/ui/android/bottombar/java/src/org/chromium/chrome/browser/ui/"
            "bottombar/BareToolbarLayout.java"
        )
        self.write(rel, "        return resolved;\n    }\n")
        self.assertEqual([rel], MODULE.ensure_visible_home_action(self.root))
        result = (self.root / rel).read_text(encoding="utf-8")
        self.assertIn("if (action == ActionId.HOME_BUTTON) hasHome = true;", result)
        self.assertIn("if (!hasHome) resolved[BareToolbarSlot.EXTRA] = ActionId.HOME_BUTTON;", result)
        self.assertEqual([], MODULE.ensure_visible_home_action(self.root))

if __name__ == "__main__":
    unittest.main()
