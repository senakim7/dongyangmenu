package com.example.dongyangmenu

import android.content.Intent
import android.os.Bundle
import android.view.LayoutInflater
import android.view.View
import android.view.ViewGroup
import android.view.inputmethod.EditorInfo
import android.widget.EditText
import android.widget.LinearLayout
import android.widget.TextView
import androidx.appcompat.app.AlertDialog
import androidx.fragment.app.Fragment
import androidx.recyclerview.widget.LinearLayoutManager
import androidx.recyclerview.widget.RecyclerView

class NoticeFragment : Fragment() {
    private var kind = "school"
    private var page = 1
    private var query = ""
    private var scroll = 0
    private var request: SchoolRequest? = null
    private var alive = false
    private var generation = 0
    private lateinit var results: RecyclerView
    private lateinit var status: TextView
    private lateinit var pager: LinearLayout
    private lateinit var search: EditText
    private lateinit var adapter: NoticeAdapter
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        kind = savedInstanceState?.getString("kind") ?: arguments?.getString("kind") ?: kind
        page = savedInstanceState?.getInt("page") ?: page
        query = savedInstanceState?.getString("query") ?: query
        scroll = savedInstanceState?.getInt("scroll") ?: scroll
    }
    override fun onCreateView(inflater: LayoutInflater, container: ViewGroup?, state: Bundle?): View {
        val ctx = requireContext(); alive = true
        val root = CampusUi.column(ctx, 16)
        root.addView(CampusUi.text(ctx, "공지사항", 26f, true))
        val tabs = LinearLayout(ctx)
        listOf("school" to "대학 공지", "department" to "학과 공지").forEach { (value, label) ->
            tabs.addView(CampusUi.button(ctx, label) { kind = value; page = 1; scroll = 0; load() }, LinearLayout.LayoutParams(0, -2, 1f))
        }; root.addView(tabs)
        val form = LinearLayout(ctx)
        search = EditText(ctx).apply { hint = "제목으로 검색"; textSize = 15f; setSingleLine(); setText(query); imeOptions = EditorInfo.IME_ACTION_SEARCH }
        fun submit() { query = search.text.toString().trim().take(100); page = 1; scroll = 0; load() }
        search.setOnEditorActionListener { _, action, _ -> if (action == EditorInfo.IME_ACTION_SEARCH) { submit(); true } else false }
        form.addView(search, LinearLayout.LayoutParams(0, -2, 1f)); form.addView(CampusUi.button(ctx, "검색") { submit() }); root.addView(form)
        status = CampusUi.text(ctx, "", 12f); status.accessibilityLiveRegion = View.ACCESSIBILITY_LIVE_REGION_POLITE; root.addView(status)
        root.addView(CampusUi.button(ctx, "새로고침") { load(true) })
        adapter = NoticeAdapter { link -> startActivity(Intent(ctx, WebViewActivity::class.java).putExtra("url", link)) }
        results = RecyclerView(ctx).apply { id = R.id.rvNotice; layoutManager = LinearLayoutManager(ctx); adapter = this@NoticeFragment.adapter }
        root.addView(results, LinearLayout.LayoutParams(-1, 0, 1f))
        pager = LinearLayout(ctx).apply { gravity = android.view.Gravity.CENTER }; root.addView(pager)
        return root
    }
    override fun onViewCreated(view: View, savedInstanceState: Bundle?) { load() }
    private fun load(force: Boolean = false) {
        request?.cancel(); val token = ++generation
        pager.removeAllViews(); adapter.updateList(emptyList()); status.setOnClickListener(null)
        val department = MyPrefs.getDeptCode()
        status.text = if (kind == "department") "${MyPrefs.getDeptName()} · 불러오는 중…" else "대학 공지 · 불러오는 중…"
        if (kind == "department" && department.isEmpty()) { status.text = "설정에서 학과를 선택해 주세요."; return }
        request = SchoolClient.page(kind, department, page, query, force) { data, error ->
            if (!alive || token != generation) return@page
            if (data == null) { status.text = error; return@page }
            adapter.updateList(data.items)
            status.text = if (data.compatibility) "현재 서버는 최신 공지만 제공합니다. 서버 업데이트 후 전체 조회를 지원합니다."
                else "${if (kind == "department") MyPrefs.getDeptName() else "대학 공지"} · 최신순 · ${data.page}/${data.total_pages} 페이지" + if (data.items.isEmpty()) " · 결과 없음" else " · 페이지 번호를 눌러 이동"
            val ctx = requireContext()
            fun pageButton(label: String, target: Int, enabled: Boolean = true) {
                pager.addView(CampusUi.button(ctx, label) { page = target; scroll = 0; load() }.apply { isEnabled = enabled }, LinearLayout.LayoutParams(0, -2, 1f))
            }
            pageButton("이전", page - 1, data.has_previous)
            for (number in maxOf(1, page - 1)..minOf(data.total_pages, page + 1)) pageButton(number.toString(), number, number != page)
            pageButton("다음", page + 1, data.has_next)
            if (!data.compatibility) {
                status.minimumHeight = CampusUi.dp(ctx, 48)
                status.isFocusable = true
                status.contentDescription = "${status.text}. 눌러서 페이지 직접 이동"
                status.setOnClickListener {
                    val input = EditText(ctx).apply { inputType = android.text.InputType.TYPE_CLASS_NUMBER; hint = "1 ~ ${data.total_pages}" }
                    AlertDialog.Builder(ctx).setTitle("페이지로 이동").setView(input).setNegativeButton("취소", null)
                        .setPositiveButton("이동") { _, _ -> input.text.toString().toIntOrNull()?.takeIf { it in 1..data.total_pages }?.let { page = it; scroll = 0; load() } }.show()
                }
            }
            results.scrollToPosition(scroll)
        }
    }
    override fun onSaveInstanceState(outState: Bundle) {
        super.onSaveInstanceState(outState)
        outState.putString("kind", kind); outState.putInt("page", page); outState.putString("query", query)
        outState.putInt("scroll", (results.layoutManager as LinearLayoutManager).findFirstVisibleItemPosition().coerceAtLeast(0))
    }
    override fun onDestroyView() { alive = false; generation++; request?.cancel(); super.onDestroyView() }
}
