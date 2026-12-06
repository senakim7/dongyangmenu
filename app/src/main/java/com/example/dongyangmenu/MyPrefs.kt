package com.example.dongyangmenu

import android.content.Context
import android.content.SharedPreferences
import com.google.gson.Gson
import com.google.gson.reflect.TypeToken
object MyPrefs {
    private const val PREF_NAME = "dmu_settings"
    private lateinit var prefs: SharedPreferences

    // 앱 켜질 때 딱 한 번 초기화 (MainActivity에서 호출)
    fun init(context: Context) {
        prefs = context.getSharedPreferences(PREF_NAME, Context.MODE_PRIVATE)
    }

    // 1. 학과 이름 저장 (예: "컴퓨터소프트웨어공학과")
    fun saveDeptName(name: String) {
        prefs.edit().putString("dept_name", name).apply()
    }

    // 2. 저장된 학과 이름 꺼내기
    fun getDeptName(): String {
        return prefs.getString("dept_name", "학과 미설정") ?: "학과 미설정"
    }

    // 3. 학과 코드 저장 (예: "CSE") - 서버에 보낼 때 필요
    fun saveDeptCode(code: String) {
        prefs.edit().putString("dept_code", code).apply()
    }

    // 4. 저장된 학과 코드 꺼내기
    fun getDeptCode(): String {
        return prefs.getString("dept_code", "") ?: ""
    }

    private val gson = Gson() // 데이터를 글자로 바꿔주는 도구

    // [1] 공지사항 리스트 저장하기 (Save)
    fun saveNoticeList(key: String, list: List<SchoolNotice>) {
        val json = gson.toJson(list) // 리스트 -> 외계어(JSON 문자열)로 변환
        prefs.edit().putString(key, json).apply()
    }

    // [2] 저장된 공지사항 꺼내기 (Load)
    fun getNoticeList(key: String): List<SchoolNotice>? {
        val json = prefs.getString(key, null) ?: return null // 저장된 게 없으면 null

        // 외계어(JSON) -> 다시 리스트로 복구
        val type = object : TypeToken<List<SchoolNotice>>() {}.type
        return try { gson.fromJson(json, type) } catch (_: Exception) { null }
    }
}
