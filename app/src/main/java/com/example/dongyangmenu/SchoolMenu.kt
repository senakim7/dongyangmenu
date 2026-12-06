package com.example.dongyangmenu

// 식단 데이터를 담을 그릇 (이제 별도 파일로 관리!)
data class SchoolMenu(
    val day: String,
    val menu: String,
    val date: String? = null,
    val meal: String? = null
)
