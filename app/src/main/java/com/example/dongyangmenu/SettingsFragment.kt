package com.example.dongyangmenu

import android.os.Bundle
import android.content.Intent
import android.net.Uri
import android.view.LayoutInflater
import android.view.View
import android.view.ViewGroup
import androidx.fragment.app.Fragment
import com.example.dongyangmenu.databinding.FragmentSettingsBinding

class SettingsFragment : Fragment() {

    private var _binding: FragmentSettingsBinding? = null
    private val binding get() = _binding!!

    override fun onCreateView(
        inflater: LayoutInflater, container: ViewGroup?,
        savedInstanceState: Bundle?
    ): View {
        _binding = FragmentSettingsBinding.inflate(inflater, container, false)
        return binding.root
    }

    override fun onViewCreated(view: View, savedInstanceState: Bundle?) {
        super.onViewCreated(view, savedInstanceState)
        binding.btnPrivacy.setOnClickListener { openLegal("privacy") }
        binding.btnLicenses.setOnClickListener { openLegal("licenses") }
        binding.tvVersion.text = "동양 캠퍼스 ${BuildConfig.VERSION_NAME}"
        binding.btnContact.setOnClickListener {
            try { startActivity(Intent(Intent.ACTION_SENDTO, Uri.parse("mailto:djkcookie3800@gmail.com"))) }
            catch (_: Exception) { android.widget.Toast.makeText(requireContext(), "djkcookie3800@gmail.com으로 문의해 주세요.", android.widget.Toast.LENGTH_LONG).show() }
        }

        // 현재 학과 표시
        binding.tvCurrentDept.text = "현재 학과: ${MyPrefs.getDeptName()}"

        // 학과 변경 버튼
        binding.btnChangeDept.setOnClickListener {
            if (activity is MainActivity) {
                (activity as MainActivity).showDeptDialog()
            }
        }
    }

    private fun openLegal(document: String) {
        startActivity(Intent(requireContext(), LegalActivity::class.java).putExtra("document", document))
    }

    override fun onDestroyView() {
        super.onDestroyView()
        _binding = null
    }
}
