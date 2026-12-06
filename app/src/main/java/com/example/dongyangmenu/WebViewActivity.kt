package com.example.dongyangmenu

import android.app.DownloadManager
import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.content.IntentFilter
import android.net.Uri
import android.os.Bundle
import android.os.Environment
import android.view.View
import android.webkit.WebResourceRequest
import android.webkit.WebSettings
import android.webkit.WebView
import android.webkit.WebViewClient
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.Toast
import androidx.appcompat.app.AppCompatActivity
import retrofit2.Call
import retrofit2.Callback
import retrofit2.Response

class WebViewActivity : AppCompatActivity() {
    private var call: Call<NoticeDetail>? = null
    private lateinit var webView: WebView
    private val pendingDownloads = mutableSetOf<Long>()
    private val completed = object : BroadcastReceiver() {
        override fun onReceive(context: Context, intent: Intent) {
            val id = intent.getLongExtra(DownloadManager.EXTRA_DOWNLOAD_ID, -1)
            if (!pendingDownloads.remove(id)) return
            val manager = getSystemService(DownloadManager::class.java)
            manager.query(DownloadManager.Query().setFilterById(id)).use { cursor ->
                if (cursor.moveToFirst()) {
                    val status = cursor.getInt(cursor.getColumnIndexOrThrow(DownloadManager.COLUMN_STATUS))
                    Toast.makeText(context, if (status == DownloadManager.STATUS_SUCCESSFUL) "다운로드 폴더에 파일을 저장했습니다." else "다운로드에 실패했습니다. 원본 게시글에서 확인해 주세요.", Toast.LENGTH_LONG).show()
                }
            }
        }
    }
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val source = intent.getStringExtra("url") ?: run { finish(); return }
        val uri = Uri.parse(source)
        val hosts = setOf("www.dongyang.ac.kr", "dongyang.ac.kr", "www.dmu.ac.kr", "m.dongyang.ac.kr", "m.dmu.ac.kr")
        if (uri.scheme != "https" || uri.host !in hosts) { finish(); return }
        val path = uri.path ?: run { finish(); return }
        val root = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL }
        val top = LinearLayout(this).apply { setPadding(16, 4, 16, 4) }
        top.addView(CampusUi.button(this, "목록으로") { finish() }, LinearLayout.LayoutParams(0, -2, 1f))
        top.addView(CampusUi.button(this, "원본 열기") { openExternal(source) }, LinearLayout.LayoutParams(0, -2, 1f)); root.addView(top)
        val metadata = CampusUi.column(this, 16)
        val title = CampusUi.text(this, "공지를 불러오는 중…", 21f, true); metadata.addView(title)
        val info = CampusUi.text(this, "", 12f); metadata.addView(info)
        val files = CampusUi.column(this, 0); metadata.addView(files)
        root.addView(ScrollView(this).apply { addView(metadata) }, LinearLayout.LayoutParams(-1, CampusUi.dp(this, 230)))
        webView = WebView(this).apply {
            settings.javaScriptEnabled = false
            settings.allowFileAccess = false
            settings.allowContentAccess = false
            settings.mixedContentMode = WebSettings.MIXED_CONTENT_NEVER_ALLOW
            settings.useWideViewPort = true
            settings.loadWithOverviewMode = false
            settings.builtInZoomControls = true
            settings.displayZoomControls = false
            settings.textZoom = 100
            webViewClient = object : WebViewClient() {
                override fun shouldOverrideUrlLoading(view: WebView, request: WebResourceRequest): Boolean {
                    openExternal(request.url.toString()); return true
                }
            }
        }
        root.addView(webView, LinearLayout.LayoutParams(-1, 0, 1f)); setContentView(root)
        CampusUi.fitSystemBars(this, root)
        registerReceiver(completed, IntentFilter(DownloadManager.ACTION_DOWNLOAD_COMPLETE), Context.RECEIVER_EXPORTED)
        fun load() {
            call?.cancel()
            call = SchoolClient.api.detail(path).also { it.enqueue(object : Callback<NoticeDetail> {
                override fun onResponse(call: Call<NoticeDetail>, response: Response<NoticeDetail>) {
                    if (isDestroyed || call.isCanceled) return
                    val data = response.body()
                    if (!response.isSuccessful || data == null) {
                        title.text = "상세 본문을 불러오지 못했습니다."
                        info.text = if (response.code() == 404) "서버 업데이트 전에는 원본 열기로 본문과 첨부파일을 확인해 주세요." else "새로고침하거나 원본 게시글을 확인해 주세요."
                        files.removeAllViews(); files.addView(CampusUi.button(this@WebViewActivity, "다시 시도") { load() }); return
                    }
                    title.text = data.title; info.text = "${data.date} · ${data.author}"
                    files.removeAllViews()
                    if (data.attachments.isNotEmpty()) files.addView(CampusUi.text(this@WebViewActivity, "첨부파일 ${data.attachments.size}개", 14f, true))
                    data.attachments.forEach { file ->
                        files.addView(CampusUi.button(this@WebViewActivity, "${file.type} · ${file.name} ↓") {
                            try {
                                val download = Uri.parse(SchoolClient.BASE_URL + "api/DownloadAttachment").buildUpon().appendQueryParameter("article", path).appendQueryParameter("file_id", file.id).build()
                                val filename = file.name.replace(Regex("[\\\\/\\p{Cntrl}]"), "_").take(180)
                                val request = DownloadManager.Request(download).setTitle(filename)
                                    .setNotificationVisibility(DownloadManager.Request.VISIBILITY_VISIBLE_NOTIFY_COMPLETED)
                                    .setDestinationInExternalPublicDir(Environment.DIRECTORY_DOWNLOADS, filename)
                                pendingDownloads.add(getSystemService(DownloadManager::class.java).enqueue(request))
                                Toast.makeText(this@WebViewActivity, "다운로드를 시작했습니다.", Toast.LENGTH_SHORT).show()
                            } catch (error: Exception) { Toast.makeText(this@WebViewActivity, "파일 저장을 시작하지 못했습니다.", Toast.LENGTH_LONG).show() }
                        })
                    }
                    val html = """<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src https://www.dongyang.ac.kr https://www.dmu.ac.kr https://m.dongyang.ac.kr https://m.dmu.ac.kr; style-src 'unsafe-inline'"><style>
                        :root{color-scheme:light dark}body{margin:0;padding:18px;font:16px/1.85 sans-serif;overflow-wrap:anywhere}*{box-sizing:border-box;max-width:100%}img{max-width:100%!important;height:auto!important}.table-scroll{overflow-x:auto;margin:18px 0}table{border-collapse:collapse;min-width:560px;max-width:none;width:100%}td,th{border:1px solid #9ba8bc;padding:10px;min-width:90px}pre{white-space:pre-wrap}a{color:#407bee}p{margin:0 0 1em}
                    </style></head><body>${data.html}</body></html>"""
                    webView.loadDataWithBaseURL("https://www.dongyang.ac.kr", html, "text/html", "UTF-8", null)
                }
                override fun onFailure(call: Call<NoticeDetail>, t: Throwable) {
                    if (!isDestroyed && !call.isCanceled) { title.text = "연결을 확인해 주세요."; files.removeAllViews(); files.addView(CampusUi.button(this@WebViewActivity, "다시 시도") { load() }) }
                }
            }) }
        }
        load()
    }
    private fun openExternal(url: String) {
        val uri = Uri.parse(url)
        if (uri.scheme !in setOf("https", "http", "mailto", "tel")) return
        try { startActivity(Intent(Intent.ACTION_VIEW, uri)) } catch (_: Exception) { Toast.makeText(this, "연결할 앱이 없습니다.", Toast.LENGTH_SHORT).show() }
    }
    override fun onDestroy() {
        call?.cancel()
        if (::webView.isInitialized) { webView.stopLoading(); webView.destroy(); unregisterReceiver(completed) }
        super.onDestroy()
    }
}
