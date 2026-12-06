package com.example.dongyangmenu

data class SchoolNotice(
    val title: String,
    val author: String,
    val date: String,
    val link: String,
    val id: String = "",
    val is_pinned: Boolean = false
)
