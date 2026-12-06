package com.example.dongyangmenu

import android.content.Intent
import androidx.test.core.app.ActivityScenario
import androidx.test.espresso.Espresso.onView
import androidx.test.espresso.action.ViewActions.click
import androidx.test.espresso.action.ViewActions.scrollTo
import androidx.test.espresso.matcher.ViewMatchers.withId
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import androidx.recyclerview.widget.RecyclerView
import org.junit.Assert.*
import org.junit.Test
import org.junit.runner.RunWith

/** Start scripts/demo-server.py, then run with -PcampusApiBaseUrl=http://127.0.0.1:8765/ and adb reverse tcp:8765 tcp:8765. */
@RunWith(AndroidJUnit4::class)
class CampusNavigationTest {
    private fun waitFor(check: () -> Boolean) {
        val end = System.currentTimeMillis() + 30_000
        while (System.currentTimeMillis() < end) {
            if (check()) return
            Thread.sleep(150)
        }
        error("Timed out waiting for demo data")
    }
    @Test fun noticesNavigateAndKeepPageAcrossTabs() {
        ActivityScenario.launch(MainActivity::class.java).use { scenario ->
            onView(withId(R.id.nav_notice)).perform(click())
            waitFor {
                var loaded = false
                scenario.onActivity { loaded = (it.findViewById<RecyclerView>(R.id.rvNotice)?.adapter?.itemCount ?: 0) > 0 }
                loaded
            }
            onView(androidx.test.espresso.matcher.ViewMatchers.withText("다음")).perform(click())
            waitFor {
                var second = false
                scenario.onActivity { activity ->
                    val list = activity.findViewById<RecyclerView>(R.id.rvNotice)
                    val text = (list.parent as android.view.ViewGroup).getChildAt(3) as android.widget.TextView
                    second = text.text.contains("2/")
                }; second
            }
            onView(withId(R.id.nav_menu)).perform(click())
            onView(withId(R.id.nav_notice)).perform(click())
            scenario.onActivity { activity ->
                val list = activity.findViewById<RecyclerView>(R.id.rvNotice)
                val text = (list.parent as android.view.ViewGroup).getChildAt(3) as android.widget.TextView
                assertTrue(text.text.contains("2/"))
            }
        }
    }
    @Test fun safeDetailDisablesJavascriptAndLoads() {
        val context = InstrumentationRegistry.getInstrumentation().targetContext
        val intent = Intent(context, WebViewActivity::class.java).putExtra("url", "https://www.dongyang.ac.kr/bbs/demo/900/900003/artclView.do")
        ActivityScenario.launch<WebViewActivity>(intent).use { scenario ->
            waitFor {
                var loaded = false
                scenario.onActivity { activity ->
                    val root = activity.findViewById<android.view.ViewGroup>(android.R.id.content).getChildAt(0) as android.view.ViewGroup
                    val web = root.getChildAt(2) as android.webkit.WebView
                    assertFalse(web.settings.javaScriptEnabled)
                    loaded = web.url != null
                }; loaded
            }
        }
    }
    @Test fun koreanAttachmentIsSavedAndReadable() {
        val context = InstrumentationRegistry.getInstrumentation().targetContext
        val intent = Intent(context, WebViewActivity::class.java).putExtra("url", "https://www.dongyang.ac.kr/bbs/demo/900/900003/artclView.do")
        ActivityScenario.launch<WebViewActivity>(intent).use { scenario ->
            waitFor {
                var loaded = false
                scenario.onActivity { activity ->
                    val root = activity.findViewById<android.view.ViewGroup>(android.R.id.content).getChildAt(0) as android.view.ViewGroup
                    loaded = (root.getChildAt(2) as android.webkit.WebView).url != null
                }; loaded
            }
            onView(androidx.test.espresso.matcher.ViewMatchers.withText(org.hamcrest.Matchers.containsString("예시 장학 신청서.pdf"))).perform(scrollTo(), click())
            val manager = context.getSystemService(android.app.DownloadManager::class.java)
            var savedId = -1L
            waitFor {
                manager.query(android.app.DownloadManager.Query()).use { cursor ->
                    while (cursor.moveToNext()) {
                        val title = cursor.getString(cursor.getColumnIndexOrThrow(android.app.DownloadManager.COLUMN_TITLE))
                        val status = cursor.getInt(cursor.getColumnIndexOrThrow(android.app.DownloadManager.COLUMN_STATUS))
                        if (title.contains("예시 장학 신청서.pdf") && status == android.app.DownloadManager.STATUS_SUCCESSFUL) {
                            savedId = cursor.getLong(cursor.getColumnIndexOrThrow(android.app.DownloadManager.COLUMN_ID))
                            assertTrue(cursor.getLong(cursor.getColumnIndexOrThrow(android.app.DownloadManager.COLUMN_TOTAL_SIZE_BYTES)) > 0)
                            break
                        }
                    }
                }; savedId > 0
            }
            context.contentResolver.openInputStream(manager.getUriForDownloadedFile(savedId)).use { stream ->
                val signature = ByteArray(5)
                assertEquals(5, stream!!.read(signature))
                assertEquals("%PDF-", String(signature, Charsets.US_ASCII))
            }
        }
    }
}
