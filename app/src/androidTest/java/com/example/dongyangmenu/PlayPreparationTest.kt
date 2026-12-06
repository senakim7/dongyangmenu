package com.example.dongyangmenu

import android.content.Intent
import android.graphics.Rect
import android.webkit.WebView
import android.graphics.Bitmap
import java.io.File
import androidx.test.core.app.ActivityScenario
import androidx.test.espresso.Espresso.onView
import androidx.test.espresso.Espresso.pressBack
import androidx.test.espresso.action.ViewActions.click
import androidx.test.espresso.action.ViewActions.scrollTo
import androidx.test.espresso.matcher.ViewMatchers.withId
import androidx.test.espresso.matcher.ViewMatchers.isDisplayed
import androidx.test.espresso.assertion.ViewAssertions.matches
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import org.junit.Assert.*
import org.junit.Test
import org.junit.runner.RunWith

@RunWith(AndroidJUnit4::class)
class PlayPreparationTest {
    private fun screenshot(name: String) {
        val instrumentation = InstrumentationRegistry.getInstrumentation()
        instrumentation.waitForIdleSync()
        instrumentation.uiAutomation.waitForIdle(500, 5000)
        val target = File(instrumentation.targetContext.getExternalFilesDir(null), "play-$name.png")
        instrumentation.uiAutomation.takeScreenshot().useBitmap { bitmap ->
            target.outputStream().use { bitmap.compress(Bitmap.CompressFormat.PNG, 100, it) }
        }
    }

    private inline fun Bitmap.useBitmap(action: (Bitmap) -> Unit) {
        try { action(this) } finally { recycle() }
    }
    private fun awaitTitle(scenario: ActivityScenario<LegalActivity>, expected: String) {
        val end = System.currentTimeMillis() + 15000
        while (System.currentTimeMillis() < end) {
            var loaded = false
            scenario.onActivity {
                val web = it.findViewById<WebView>(R.id.legal_webview)
                assertFalse(web.settings.javaScriptEnabled)
                assertFalse(web.settings.allowFileAccess)
                assertFalse(web.settings.allowContentAccess)
                assertTrue(web.settings.blockNetworkLoads)
                loaded = web.title?.contains(expected) == true
            }
            if (loaded) return
            Thread.sleep(100)
        }
        fail("Legal document did not render offline")
    }

    @Test fun bothLegalDocumentsRenderWithoutNetworkOrJavascript() {
        val context = InstrumentationRegistry.getInstrumentation().targetContext
        for ((key, title) in listOf("privacy" to "개인정보처리방침", "licenses" to "오픈소스 라이선스")) {
            val intent = Intent(context, LegalActivity::class.java).putExtra("document", key)
            ActivityScenario.launch<LegalActivity>(intent).use {
                awaitTitle(it, title)
                screenshot(key)
            }
        }
    }

    @Test fun settingsOpensLegalScreenAndBackKeepsSettings() {
        ActivityScenario.launch(MainActivity::class.java).use {
            onView(withId(R.id.nav_settings)).perform(click())
            onView(withId(R.id.btnPrivacy)).perform(scrollTo(), click())
            onView(withId(R.id.legal_webview)).check(matches(isDisplayed()))
            pressBack()
            onView(withId(R.id.btnLicenses)).perform(scrollTo()).check(matches(isDisplayed()))
        }
    }

    @Test fun contentIsInsideSystemBarInsets() {
        ActivityScenario.launch(MainActivity::class.java).use { scenario ->
            onView(withId(R.id.main_root)).check(matches(isDisplayed()))
            scenario.onActivity { activity ->
                val root = activity.findViewById<android.view.View>(R.id.main_root)
                val insets = root.rootWindowInsets
                assertNotNull(insets)
                val bars = insets.getInsets(android.view.WindowInsets.Type.systemBars() or android.view.WindowInsets.Type.displayCutout())
                assertTrue(root.paddingTop >= bars.top)
                assertTrue(root.paddingBottom >= bars.bottom)
                val nav = activity.findViewById<android.view.View>(R.id.bottom_navigation)
                val rect = Rect(); nav.getGlobalVisibleRect(rect)
                assertTrue(rect.bottom <= root.height - bars.bottom + 1)
            }
        }
    }
}
