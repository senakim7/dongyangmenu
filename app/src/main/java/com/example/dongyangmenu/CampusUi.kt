package com.example.dongyangmenu

import android.content.Context
import android.content.res.Configuration
import android.graphics.Typeface
import android.graphics.Color
import android.view.View
import android.widget.LinearLayout
import android.widget.TextView
import androidx.appcompat.app.AppCompatActivity
import androidx.core.view.ViewCompat
import androidx.core.view.WindowCompat
import androidx.core.view.WindowInsetsCompat
import com.google.android.material.button.MaterialButton
import com.google.android.material.card.MaterialCardView
import java.time.LocalDate
import java.time.ZoneId
import java.time.format.DateTimeFormatter
import java.util.Locale

object CampusUi {
    /** Apply system/cutout/keyboard space once at the root, including Android 16. */
    @Suppress("DEPRECATION")
    fun fitSystemBars(activity: AppCompatActivity, root: View) {
        WindowCompat.setDecorFitsSystemWindows(activity.window, false)
        activity.window.statusBarColor = Color.TRANSPARENT
        activity.window.navigationBarColor = Color.TRANSPARENT
        activity.window.isNavigationBarContrastEnforced = false
        val initial = intArrayOf(root.paddingLeft, root.paddingTop, root.paddingRight, root.paddingBottom)
        ViewCompat.setOnApplyWindowInsetsListener(root) { view, insets ->
            val safe = insets.getInsets(WindowInsetsCompat.Type.systemBars() or
                WindowInsetsCompat.Type.displayCutout() or WindowInsetsCompat.Type.ime())
            view.setPadding(initial[0] + safe.left, initial[1] + safe.top,
                initial[2] + safe.right, initial[3] + safe.bottom)
            WindowInsetsCompat.CONSUMED
        }
        val light = activity.resources.configuration.uiMode and Configuration.UI_MODE_NIGHT_MASK != Configuration.UI_MODE_NIGHT_YES
        WindowCompat.getInsetsController(activity.window, root).apply {
            isAppearanceLightStatusBars = light
            isAppearanceLightNavigationBars = light
        }
        root.setBackgroundColor(activity.getColor(R.color.background_gray))
        ViewCompat.requestApplyInsets(root)
    }
    fun today(): LocalDate = LocalDate.now(ZoneId.of("Asia/Seoul"))
    fun dp(context: Context, value: Int) = (value * context.resources.displayMetrics.density).toInt()
    fun column(context: Context, padding: Int = 20) = LinearLayout(context).apply {
        orientation = LinearLayout.VERTICAL
        val space = dp(context, padding); setPadding(space, space, space, space)
        layoutParams = LinearLayout.LayoutParams(-1, -2)
    }
    fun text(context: Context, value: String, size: Float = 16f, bold: Boolean = false) = TextView(context).apply {
        text = value; textSize = size; setTextColor(context.getColor(R.color.text_primary))
        if (bold) setTypeface(null, Typeface.BOLD)
        setLineSpacing(dp(context, 4).toFloat(), 1f)
        val space = dp(context, 6); setPadding(0, space, 0, space)
    }
    fun button(context: Context, value: String, action: () -> Unit) = MaterialButton(context).apply {
        text = value; minHeight = dp(context, 48); isAllCaps = false; setOnClickListener { action() }
    }
    fun card(context: Context, content: View) = MaterialCardView(context).apply {
        radius = dp(context, 16).toFloat(); cardElevation = 0f
        strokeWidth = dp(context, 1); setStrokeColor(context.getColor(R.color.card_stroke))
        setCardBackgroundColor(context.getColor(R.color.campus_surface))
        layoutParams = LinearLayout.LayoutParams(-1, -2).apply { bottomMargin = dp(context, 16) }; addView(content)
    }
    fun dateLabel() = today().format(DateTimeFormatter.ofPattern("M월 d일 EEEE", Locale.KOREAN))
}
