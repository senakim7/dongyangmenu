package com.example.dongyangmenu

import android.view.LayoutInflater
import android.view.ViewGroup
import androidx.recyclerview.widget.RecyclerView
import com.example.dongyangmenu.databinding.ItemNoticeBinding

class NoticeAdapter(
    private var items: List<SchoolNotice> = emptyList(),
    private val onItemClick: (String) -> Unit
) : RecyclerView.Adapter<NoticeAdapter.NoticeViewHolder>() {

    class NoticeViewHolder(val binding: ItemNoticeBinding) : RecyclerView.ViewHolder(binding.root)

    override fun onCreateViewHolder(parent: ViewGroup, viewType: Int): NoticeViewHolder {
        val binding = ItemNoticeBinding.inflate(LayoutInflater.from(parent.context), parent, false)
        return NoticeViewHolder(binding)
    }

    override fun onBindViewHolder(holder: NoticeViewHolder, position: Int) {
        val item = items[position]
        holder.binding.tvNoticeTitle.text = if (item.is_pinned) "고정 · ${item.title}" else item.title
        holder.binding.tvNoticeDate.text = item.date
        holder.binding.tvNoticeAuthor.text = item.author

        holder.itemView.setOnClickListener {
            onItemClick(item.link)
        }
    }

    override fun getItemCount() = items.size

    fun updateList(newItems: List<SchoolNotice>) {
        items = newItems
        notifyDataSetChanged()
    }
}
