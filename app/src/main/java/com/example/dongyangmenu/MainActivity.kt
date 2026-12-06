package com.example.dongyangmenu

import android.os.Bundle
import android.widget.Toast
import androidx.appcompat.app.AlertDialog
import androidx.appcompat.app.AppCompatActivity
import androidx.fragment.app.Fragment
import com.google.android.material.bottomnavigation.BottomNavigationView

class MainActivity : AppCompatActivity() {

    // [데이터] 님이 찾아내신 학과 리스트 (서버의 키값과 순서가 일치해야 함!)
    val deptNames = arrayOf(
        "기계공학과", "기계설계공학과", "자동화공학과", "로봇소프트웨어공학과",
        "전기공학과", "반도체전자공학과", "정보통신공학과", "소방안전관리학과",
        "웹응용소프트웨어공학과", "컴퓨터소프트웨어공학과", "인공지능소프트웨어학과",
        "생명화학공학과", "바이오융합공학과", "건축과", "실내건축디자인과",
        "시각디자인과", "ARVR콘텐츠디자인과",
        "경영학과", "세무회계학과", "유통마케팅학과", "호텔관광학과",
        "경영정보학과", "빅데이터경영과", "자유전공학과"
    )

    val deptCodes = arrayOf(
        "ME", "ME_DES", "AUTO", "ROBOT",
        "ELEC", "SEMI", "INFO", "FIRE",
        "WEB", "CSE", "AI",
        "CHEM", "BIO", "ARCH", "IND",
        "VIS", "ARVR",
        "BIZ", "TAX", "MKT", "HOTEL",
        "MIS", "BIG", "FREE"
    )

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContentView(R.layout.activity_main)
        CampusUi.fitSystemBars(this, findViewById(R.id.main_root))

        // 1. 저장소 켜기
        MyPrefs.init(this)

        // 2. 앱 켤 때: 저장된 학과가 "없으면" 선택창 띄우기

        val bottomNav = findViewById<BottomNavigationView>(R.id.bottom_navigation)

        if (savedInstanceState == null) loadFragment(HomeFragment(), R.id.nav_home.toString())

        bottomNav.setOnItemSelectedListener { item ->
            when (item.itemId) {
                R.id.nav_home -> {
                    loadFragment(HomeFragment(), R.id.nav_home.toString())
                    true
                }
                R.id.nav_menu -> {
                    loadFragment(MenuFragment(), R.id.nav_menu.toString())
                    true
                }
                R.id.nav_notice -> {
                    loadFragment(NoticeFragment(), R.id.nav_notice.toString())
                    true
                }
                R.id.nav_settings -> {
                    loadFragment(SettingsFragment(), R.id.nav_settings.toString())
                    true
                }
                else -> false
            }
        }
    }

    // 학과 선택 팝업 (언제든 다시 띄울 수 있게 함수로 만듦)
    fun showDeptDialog() {
        val builder = AlertDialog.Builder(this)
        builder.setTitle("학과를 선택해주세요")

        builder.setItems(deptNames) { _, which ->
            val selectedName = deptNames[which]
            val selectedCode = deptCodes[which]

            // ★ 여기서 저장! (다음에 앱 켜면 기억함)
            MyPrefs.saveDeptName(selectedName)
            MyPrefs.saveDeptCode(selectedCode)
            SchoolClient.clearCache()
            supportFragmentManager.fragments.filter { it.isHidden }.forEach {
                supportFragmentManager.beginTransaction().remove(it).commitNow()
            }

            Toast.makeText(this, "$selectedName 설정 완료!", Toast.LENGTH_SHORT).show()

            // 현재 보고 있는 화면 새로고침 (변경사항 반영)
            val currentFragment = supportFragmentManager.fragments.firstOrNull { !it.isHidden }
            if (currentFragment is NoticeFragment) {
                refreshCurrent()
            } else if (currentFragment is SettingsFragment) {
                refreshCurrent()
            }
        }

        // 처음 선택할 땐 취소 못 하게 막기
        // (설정이 안 되어있을 때만 막아야 하는데, 간단히 처리)
        if (MyPrefs.getDeptName() == "학과 미설정") {
            builder.setCancelable(false)
        } else {
            builder.setCancelable(true)
        }
        builder.show()
    }

    fun navigate(id: Int) { findViewById<BottomNavigationView>(R.id.bottom_navigation).selectedItemId = id }

    fun openNotices(kind: String) {
        supportFragmentManager.findFragmentByTag(R.id.nav_notice.toString())?.let {
            supportFragmentManager.beginTransaction().remove(it).commitNow()
        }
        val fragment = NoticeFragment().apply { arguments = Bundle().apply { putString("kind", kind) } }
        loadFragment(fragment, R.id.nav_notice.toString())
        navigate(R.id.nav_notice)
    }

    fun refreshCurrent() {
        val current = supportFragmentManager.fragments.firstOrNull { !it.isHidden } ?: return
        supportFragmentManager.beginTransaction().detach(current).commitNow()
        supportFragmentManager.beginTransaction().attach(current).commitNow()
    }

    private fun loadFragment(fragment: Fragment, tag: String) {
        val existing = supportFragmentManager.findFragmentByTag(tag)
        val transaction = supportFragmentManager.beginTransaction()
        supportFragmentManager.fragments.filter { !it.isHidden }.forEach { transaction.hide(it) }
        if (existing == null) transaction.add(R.id.fragment_container, fragment, tag) else transaction.show(existing)
        transaction.commitNow()
    }
}
