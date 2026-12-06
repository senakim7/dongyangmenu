package com.example.dongyangmenu

import android.os.Bundle
import android.view.LayoutInflater
import android.view.View
import android.view.ViewGroup
import android.widget.LinearLayout
import android.widget.ScrollView
import androidx.fragment.app.Fragment
import retrofit2.Call
import retrofit2.Callback
import retrofit2.Response

class MenuFragment : Fragment() {
    private var alive = false
    private var call: Call<*>? = null
    private lateinit var content: LinearLayout
    override fun onCreateView(inflater: LayoutInflater, container: ViewGroup?, state: Bundle?): View {
        alive = true
        content = CampusUi.column(requireContext())
        load()
        return ScrollView(requireContext()).apply { addView(content) }
    }
    private fun load() {
        call?.cancel(); content.removeAllViews(); val ctx = requireContext()
        content.addView(CampusUi.text(ctx, "이번 주, 맛있는 한 끼", 25f, true))
        content.addView(CampusUi.text(ctx, CampusUi.dateLabel(), 14f))
        content.addView(CampusUi.button(ctx, "새로고침") { load() })
        val status = CampusUi.text(ctx, "식단을 불러오는 중…", 14f); content.addView(status)
        fun display(items: List<SchoolMenu>, legacy: Boolean) {
            status.text = if (legacy) "학교에서 제공 중인 주간 식단 · 날짜 정보는 원본에서 확인하세요." else "학교 제공 식단 · 갱신 캐시 최대 10분"
            if (items.isEmpty()) status.text = "등록된 식단이 없습니다."
            items.forEach { item ->
                val card = CampusUi.column(ctx)
                val today = item.date == CampusUi.today().toString()
                card.addView(CampusUi.text(ctx, "${if (today) "오늘 · " else ""}${item.date ?: ""} ${item.day.removeSuffix("요일")}요일", 18f, true))
                item.meal?.let { card.addView(CampusUi.text(ctx, it, 12f, true)) }
                card.addView(CampusUi.text(ctx, item.menu.ifBlank { "등록된 식단이 없습니다." }, 16f))
                content.addView(CampusUi.card(ctx, card))
            }
        }
        val primary = SchoolClient.api.menu(CampusUi.today().toString()); call = primary
        primary.enqueue(object : Callback<MenuPage> {
            override fun onResponse(call: Call<MenuPage>, response: Response<MenuPage>) {
                if (!alive || call.isCanceled) return
                if (response.isSuccessful && response.body() != null) display(response.body()!!.items, false)
                else if (response.code() == 404) {
                    val fallback = SchoolClient.api.legacyMenu(); this@MenuFragment.call = fallback
                    fallback.enqueue(object : Callback<List<SchoolMenu>> {
                        override fun onResponse(call: Call<List<SchoolMenu>>, response: Response<List<SchoolMenu>>) {
                            if (alive && !call.isCanceled) {
                                if (response.isSuccessful && response.body() != null) display(response.body()!!, true)
                                else status.text = "식단 조회에 실패했습니다. 새로고침해 주세요."
                            }
                        }
                        override fun onFailure(call: Call<List<SchoolMenu>>, t: Throwable) { if (alive && !call.isCanceled) status.text = "인터넷 연결을 확인해 주세요." }
                    })
                } else status.text = "식단 조회에 실패했습니다. 새로고침해 주세요."
            }
            override fun onFailure(call: Call<MenuPage>, t: Throwable) { if (alive && !call.isCanceled) status.text = "인터넷 연결을 확인해 주세요." }
        })
    }
    override fun onDestroyView() { alive = false; call?.cancel(); super.onDestroyView() }
}
