package com.example.dongyangmenu

import android.view.LayoutInflater
import android.view.ViewGroup
import androidx.recyclerview.widget.RecyclerView
import com.example.dongyangmenu.databinding.ItemMenuBinding

class MenuAdapter(private var items: List<SchoolMenu> = emptyList()) :
    RecyclerView.Adapter<MenuAdapter.MenuViewHolder>() {

    class MenuViewHolder(val binding: ItemMenuBinding) : RecyclerView.ViewHolder(binding.root)

    override fun onCreateViewHolder(parent: ViewGroup, viewType: Int): MenuViewHolder {
        val binding = ItemMenuBinding.inflate(LayoutInflater.from(parent.context), parent, false)
        return MenuViewHolder(binding)
    }

    override fun onBindViewHolder(holder: MenuViewHolder, position: Int) {
        val item = items[position]
        // If data is "월", make it "월요일". If it already has "요일", keep it.
        val dayText = if (item.day.endsWith("요일")) item.day else "${item.day}요일"
        holder.binding.tvDay.text = dayText
        holder.binding.tvMenuContent.text = item.menu
    }

    override fun getItemCount() = items.size

    fun updateList(newItems: List<SchoolMenu>) {
        items = newItems
        notifyDataSetChanged()
    }
}
