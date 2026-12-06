package com.example.dongyangmenu

import okhttp3.OkHttpClient
import retrofit2.Call
import retrofit2.Callback
import retrofit2.Response
import retrofit2.Retrofit
import retrofit2.converter.gson.GsonConverterFactory
import retrofit2.http.GET
import retrofit2.http.Query
import java.util.concurrent.TimeUnit

data class NoticePage(val items: List<SchoolNotice>, val page: Int, val total_pages: Int,
    val total_count: Int?, val has_previous: Boolean, val has_next: Boolean,
    val updated_at: String = "", val compatibility: Boolean = false)
data class MenuPage(val items: List<SchoolMenu>, val updated_at: String = "")
data class NoticeFile(val id: String, val name: String, val type: String, val size: Long?)
data class NoticeDetail(val title: String, val date: String, val author: String,
    val source_url: String, val html: String, val attachments: List<NoticeFile>)
interface SchoolApi {
    @GET("api/NoticePage") fun page(@Query("kind") kind: String, @Query("dept_code") dept: String,
        @Query("page") page: Int, @Query("q") query: String): Call<NoticePage>
    @GET("api/MenuPage") fun menu(@Query("date") date: String): Call<MenuPage>
    @GET("api/NoticeDetail") fun detail(@Query("article") article: String): Call<NoticeDetail>
    @GET("api/GetSchoolNotice") fun legacySchool(): Call<List<SchoolNotice>>
    @GET("api/GetDeptNotice") fun legacyDept(@Query("dept_code") dept: String): Call<List<SchoolNotice>>
    @GET("api/GetSchoolMenu") fun legacyMenu(): Call<List<SchoolMenu>>
}
class SchoolRequest {
    private val calls = mutableListOf<Call<*>>()
    private var cancelled = false
    fun add(call: Call<*>) { if (cancelled) call.cancel() else calls.add(call) }
    fun cancel() { cancelled = true; calls.forEach { it.cancel() } }
}
object SchoolClient {
    const val BASE_URL = BuildConfig.API_BASE_URL
    val api: SchoolApi = Retrofit.Builder().baseUrl(BASE_URL)
        .client(OkHttpClient.Builder().connectTimeout(5, TimeUnit.SECONDS).readTimeout(25, TimeUnit.SECONDS)
            .callTimeout(35, TimeUnit.SECONDS).retryOnConnectionFailure(true).build())
        .addConverterFactory(GsonConverterFactory.create()).build().create(SchoolApi::class.java)
    private val cache = object : LinkedHashMap<String, Pair<Long, NoticePage>>(32, .75f, true) {
        override fun removeEldestEntry(eldest: MutableMap.MutableEntry<String, Pair<Long, NoticePage>>?) = size > 40
    }
    fun clearCache() = cache.clear()
    fun page(kind: String, dept: String, page: Int, query: String, force: Boolean = false,
        done: (NoticePage?, String?) -> Unit): SchoolRequest {
        val request = SchoolRequest(); val key = "$kind:$dept:$page:$query"
        cache[key]?.let { if (!force && System.currentTimeMillis() - it.first < 120_000) { done(it.second, null); return request } }
        val call = api.page(kind, dept, page, query); request.add(call)
        call.enqueue(object : Callback<NoticePage> {
            override fun onResponse(call: Call<NoticePage>, response: Response<NoticePage>) {
                if (call.isCanceled) return
                val result = response.body()
                if (response.isSuccessful && result != null) {
                    cache[key] = System.currentTimeMillis() to result; done(result, null)
                } else if (response.code() == 404 && page == 1 && query.isEmpty()) {
                    val legacy = if (kind == "department") api.legacyDept(dept) else api.legacySchool(); request.add(legacy)
                    legacy.enqueue(object : Callback<List<SchoolNotice>> {
                        override fun onResponse(call: Call<List<SchoolNotice>>, response: Response<List<SchoolNotice>>) {
                            if (call.isCanceled) return
                            val items = response.body()
                            if (response.isSuccessful && items != null) {
                                val value = NoticePage(items.distinctBy { it.link }, 1, 1, null, false, false, compatibility = true)
                                cache[key] = System.currentTimeMillis() to value; done(value, null)
                            } else done(null, "공지를 불러오지 못했습니다. (${response.code()})")
                        }
                        override fun onFailure(call: Call<List<SchoolNotice>>, t: Throwable) { if (!call.isCanceled) done(null, "네트워크 연결을 확인해 주세요.") }
                    })
                } else done(null, when (response.code()) {
                    404 -> "서버 업데이트 후 전체 페이지와 검색을 이용할 수 있습니다."
                    429 -> "요청이 많습니다. 잠시 후 새로고침해 주세요."
                    else -> "공지를 불러오지 못했습니다. (${response.code()})"
                })
            }
            override fun onFailure(call: Call<NoticePage>, t: Throwable) { if (!call.isCanceled) done(null, "학교 서버에 연결하지 못했습니다. 다시 시도해 주세요.") }
        }); return request
    }
}
