package com.example.dongyangmenu

import android.content.Intent
import android.os.Bundle
import android.view.LayoutInflater
import android.view.View
import android.view.ViewGroup
import android.widget.ScrollView
import androidx.fragment.app.Fragment
import retrofit2.Call
import retrofit2.Callback
import retrofit2.Response

class HomeFragment : Fragment() {
    private val requests = mutableListOf<SchoolRequest>()
    private var menuCall: Call<MenuPage>? = null
    private var alive = false
    override fun onCreateView(inflater: LayoutInflater, container: ViewGroup?, state: Bundle?): View {
        alive = true
        val ctx = requireContext(); val root = CampusUi.column(ctx)
        root.addView(CampusUi.text(ctx, "DONGYANG CAMPUS", 11f, true).apply { setTextColor(ctx.getColor(R.color.dongyang_blue)) })
        root.addView(CampusUi.text(ctx, "학교생활, 한눈에.", 28f, true))
        root.addView(CampusUi.text(ctx, CampusUi.dateLabel(), 14f))
        val meal = CampusUi.column(ctx); meal.addView(CampusUi.text(ctx, "오늘의 학식", 20f, true))
        val mealText = CampusUi.text(ctx, "식단을 불러오는 중…", 16f); meal.addView(mealText)
        meal.addView(CampusUi.button(ctx, "주간 식단 전체 보기") { (activity as MainActivity).navigate(R.id.nav_menu) })
        root.addView(CampusUi.card(ctx, meal))
        menuCall = SchoolClient.api.menu(CampusUi.today().toString()).also { it.enqueue(object : Callback<MenuPage> {
            override fun onResponse(call: Call<MenuPage>, response: Response<MenuPage>) {
                if (!alive) return
                val item = response.body()?.items?.find { it.date == CampusUi.today().toString() }
                mealText.text = item?.menu?.takeIf { it.isNotBlank() } ?: if (response.isSuccessful) "학교에서 오늘의 식단을 제공하지 않았어요." else "주간 식단에서 현재 제공되는 메뉴를 확인해 주세요."
            }
            override fun onFailure(call: Call<MenuPage>, t: Throwable) { if (alive && !call.isCanceled) mealText.text = "식단을 불러오지 못했어요. 주간 식단에서 다시 시도해 주세요." }
        }) }
        listOf("school" to "최근 대학 공지", "department" to "최근 학과 공지").forEach { (kind, label) ->
            val content = CampusUi.column(ctx); content.addView(CampusUi.text(ctx, label, 20f, true))
            val list = CampusUi.column(ctx, 0); val loading = CampusUi.text(ctx, "공지를 불러오는 중…", 14f); list.addView(loading); content.addView(list)
            content.addView(CampusUi.button(ctx, "전체 보기") { (activity as MainActivity).openNotices(kind) }); root.addView(CampusUi.card(ctx, content))
            if (kind == "department" && MyPrefs.getDeptCode().isEmpty()) loading.text = "설정에서 내 학과를 선택해 주세요."
            else requests.add(SchoolClient.page(kind, MyPrefs.getDeptCode(), 1, "") { data, error ->
                if (!alive) return@page
                list.removeAllViews()
                if (data == null) list.addView(CampusUi.text(ctx, error ?: "연결 오류", 14f))
                else {
                    data.items.sortedByDescending { it.date }.take(3).forEach { notice ->
                        val item = CampusUi.column(ctx, 8)
                        item.addView(CampusUi.text(ctx, notice.title, 15f, true)); item.addView(CampusUi.text(ctx, notice.date, 12f))
                        item.isClickable = true; item.isFocusable = true
                        item.setOnClickListener { startActivity(Intent(ctx, WebViewActivity::class.java).putExtra("url", notice.link)) }; list.addView(item)
                    }
                    if (data.items.isEmpty()) list.addView(CampusUi.text(ctx, "등록된 공지가 없습니다.", 14f))
                }
            })
        }
        root.addView(CampusUi.button(ctx, "새로고침") { SchoolClient.clearCache(); (activity as MainActivity).refreshCurrent() })
        return ScrollView(ctx).apply { isFillViewport = true; addView(root) }
    }
    override fun onDestroyView() { alive = false; requests.forEach { it.cancel() }; requests.clear(); menuCall?.cancel(); super.onDestroyView() }
}
