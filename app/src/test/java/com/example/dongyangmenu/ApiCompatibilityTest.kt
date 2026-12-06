package com.example.dongyangmenu

import com.google.gson.Gson
import org.junit.Assert.*
import org.junit.Test
import retrofit2.Retrofit
import retrofit2.converter.gson.GsonConverterFactory

class ApiCompatibilityTest {
    @Test fun koreanDetailAndNullableFileSizeDeserialize() {
        val value = Gson().fromJson("""{"title":"장학 안내","date":"2026-10-28","author":"학생지원팀","source_url":"https://www.dongyang.ac.kr/bbs/dmu/677/1/artclView.do","html":"<p>본문</p>","attachments":[{"id":"10","name":"신청서.pdf","type":"PDF","size":null}]}""", NoticeDetail::class.java)
        assertEquals("장학 안내", value.title)
        assertEquals("신청서.pdf", value.attachments.single().name)
        assertNull(value.attachments.single().size)
    }

    @Test fun paginationAndLegacyArrayRemainCompatible() {
        val page = Gson().fromJson("""{"items":[],"page":2,"total_pages":2,"total_count":null,"has_previous":true,"has_next":false}""", NoticePage::class.java)
        assertEquals(2, page.page)
        assertTrue(page.has_previous)
        assertFalse(page.has_next)
        assertNull(page.total_count)
        val legacy = Gson().fromJson("""[{"title":"공지","date":"2026.10.28","link":"https://www.dongyang.ac.kr/bbs/dmu/677/1/artclView.do"}]""", Array<SchoolNotice>::class.java)
        assertEquals("공지", legacy.single().title)
    }

    @Test fun retrofitEncodesKoreanSearchAndAttachmentArticle() {
        val api = Retrofit.Builder().baseUrl("https://dongyangmenu-2026.azurewebsites.net/")
            .addConverterFactory(GsonConverterFactory.create()).build().create(SchoolApi::class.java)
        val request = api.page("department", "CSE", 2, "장학 & 신청").request()
        assertEquals("장학 & 신청", request.url.queryParameter("q"))
        assertEquals("2", request.url.queryParameter("page"))
        assertEquals("https", request.url.scheme)
        val article = "/bbs/dmu/677/1/artclView.do"
        assertEquals(article, api.detail(article).request().url.queryParameter("article"))
    }
}
