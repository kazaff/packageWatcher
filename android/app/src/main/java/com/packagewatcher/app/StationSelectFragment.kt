package com.packagewatcher.app

import android.os.Bundle
import android.view.LayoutInflater
import android.view.View
import android.view.ViewGroup
import android.widget.Button
import android.widget.Toast
import androidx.fragment.app.Fragment
import androidx.lifecycle.lifecycleScope
import androidx.recyclerview.widget.LinearLayoutManager
import androidx.recyclerview.widget.RecyclerView
import kotlinx.coroutines.launch

class StationSelectFragment : Fragment() {

    private var selectedStation: String? = null
    private lateinit var confirmButton: Button

    override fun onCreateView(
        inflater: LayoutInflater, container: ViewGroup?, savedInstanceState: Bundle?
    ): View = inflater.inflate(R.layout.fragment_station_select, container, false)

    override fun onViewCreated(view: View, savedInstanceState: Bundle?) {
        super.onViewCreated(view, savedInstanceState)
        confirmButton = view.findViewById(R.id.confirmButton)
        val recycler: RecyclerView = view.findViewById(R.id.stationRecyclerView)
        recycler.layoutManager = LinearLayoutManager(requireContext())

        lifecycleScope.launch {
            try {
                val stations = RetrofitClient.api.getStations()
                recycler.adapter = StationAdapter(stations) { station ->
                    selectedStation = station
                    confirmButton.isEnabled = true
                }
            } catch (e: Exception) {
                Toast.makeText(requireContext(), "加载工位失败: ${e.message}", Toast.LENGTH_LONG).show()
            }
        }

        confirmButton.setOnClickListener {
            selectedStation?.let { station ->
                parentFragmentManager.beginTransaction()
                    .replace(R.id.container, ScanFragment.newInstance(station))
                    .addToBackStack(null)
                    .commit()
            }
        }
    }
}

class StationAdapter(
    private val stations: List<String>,
    private val onSelect: (String) -> Unit
) : RecyclerView.Adapter<StationAdapter.ViewHolder>() {

    class ViewHolder(view: View) : RecyclerView.ViewHolder(view) {
        val textView: android.widget.TextView = view.findViewById(android.R.id.text1)
    }

    override fun onCreateViewHolder(parent: ViewGroup, viewType: Int): ViewHolder {
        val view = LayoutInflater.from(parent.context)
            .inflate(android.R.layout.simple_list_item_1, parent, false)
        return ViewHolder(view)
    }

    override fun onBindViewHolder(holder: ViewHolder, position: Int) {
        holder.textView.text = stations[position]
        holder.itemView.setOnClickListener { onSelect(stations[position]) }
    }

    override fun getItemCount() = stations.size
}
