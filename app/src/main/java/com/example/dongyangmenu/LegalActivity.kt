package com.example.dongyangmenu

import android.content.Intent
import android.os.Bundle
import android.webkit.WebResourceRequest
import android.webkit.WebSettings
import android.webkit.WebView
import android.webkit.WebViewClient
import android.widget.LinearLayout
import android.widget.Toast
import androidx.appcompat.app.AppCompatActivity

/** Bundled legal documents work offline without JavaScript or file/network access. */
class LegalActivity : AppCompatActivity() {
    private lateinit var web: WebView
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val asset = when (intent.getStringExtra("document")) {
            "privacy" -> "privacy.html"
            "licenses" -> "licenses.html"
            else -> { finish(); return }
        }
        title = if (asset == "privacy.html") "개인정보처리방침" else "오픈소스 라이선스"
        val root = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL }
        root.addView(CampusUi.button(this, "설정으로 돌아가기") { finish() })
        web = WebView(this).apply {
            id = R.id.legal_webview
            settings.javaScriptEnabled = false
            settings.allowFileAccess = false
            settings.allowContentAccess = false
            settings.blockNetworkLoads = true
            settings.mixedContentMode = WebSettings.MIXED_CONTENT_NEVER_ALLOW
            settings.builtInZoomControls = true
            settings.displayZoomControls = false
            webViewClient = object : WebViewClient() {
                override fun shouldOverrideUrlLoading(view: WebView, request: WebResourceRequest): Boolean {
                    val uri = request.url
                    if (uri.scheme in setOf("https", "mailto")) {
                        try { startActivity(Intent(Intent.ACTION_VIEW, uri)) }
                        catch (_: Exception) { Toast.makeText(this@LegalActivity, "연결할 앱이 없습니다.", Toast.LENGTH_SHORT).show() }
                    }
                    return true
                }
            }
        }
        root.addView(web, LinearLayout.LayoutParams(-1, 0, 1f))
        setContentView(root)
        CampusUi.fitSystemBars(this, root)
        val html = assets.open(asset).bufferedReader(Charsets.UTF_8).use { it.readText() }
        web.loadDataWithBaseURL("https://appassets.androidplatform.net/", html, "text/html", "UTF-8", null)
    }

    override fun onDestroy() {
        if (::web.isInitialized) { web.stopLoading(); web.destroy() }
        super.onDestroy()
    }
}
