package com.packagewatcher.app

import android.os.Bundle
import android.view.LayoutInflater
import android.view.View
import android.view.ViewGroup
import android.widget.Button
import android.widget.LinearLayout
import android.widget.TextView
import android.widget.Toast
import androidx.fragment.app.Fragment
import androidx.lifecycle.lifecycleScope
import androidx.recyclerview.widget.LinearLayoutManager
import androidx.recyclerview.widget.RecyclerView
import com.packagewatcher.app.models.StationInfo
import kotlinx.coroutines.launch

class StationSelectFragment : Fragment() {

    private var selectedStationId: String? = null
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
                    selectedStationId = station.station_id
                    confirmButton.isEnabled = true
                }
            } catch (e: Exception) {
                Toast.makeText(requireContext(), "加载工位失败: ${e.message}", Toast.LENGTH_LONG).show()
            }
        }

        confirmButton.setOnClickListener {
            selectedStationId?.let { station ->
                parentFragmentManager.beginTransaction()
                    .replace(R.id.container, ScanFragment.newInstance(station))
                    .addToBackStack(null)
                    .commit()
            }
        }
    }
}

class StationAdapter(
    private val stations: List<StationInfo>,
    private val onSelect: (StationInfo) -> Unit
) : RecyclerView.Adapter<StationAdapter.ViewHolder>() {

    private var selectedPosition = RecyclerView.NO_POSITION

    class ViewHolder(view: View) : RecyclerView.ViewHolder(view) {
        val card: LinearLayout = view.findViewById(R.id.stationCard)
        val nameText: TextView = view.findViewById(R.id.stationNameText)
        val infoText: TextView = view.findViewById(R.id.stationInfoText)
        val checkmark: TextView = view.findViewById(R.id.stationCheckmark)
    }

    override fun onCreateViewHolder(parent: ViewGroup, viewType: Int): ViewHolder {
        val view = LayoutInflater.from(parent.context)
            .inflate(R.layout.item_station, parent, false)
        return ViewHolder(view)
    }

    override fun onBindViewHolder(holder: ViewHolder, position: Int) {
        val station = stations[position]
        holder.nameText.text = "\uD83D\uDDA5\uFE0F ${station.station_id}"
        holder.infoText.text = "摄像头 #${position} · 灯 ${station.light_port}"

        val isSelected = position == selectedPosition
        holder.card.setBackgroundResource(
            if (isSelected) R.drawable.card_bg_selected else R.drawable.card_bg_normal
        )
        holder.checkmark.visibility = if (isSelected) View.VISIBLE else View.INVISIBLE

        holder.card.setOnClickListener {
            val oldPos = selectedPosition
            selectedPosition = holder.bindingAdapterPosition
            notifyItemChanged(oldPos)
            notifyItemChanged(selectedPosition)
            onSelect(station)
        }
    }

    override fun getItemCount() = stations.size
}