package com.packagewatcher.app

import android.os.Bundle
import android.view.LayoutInflater
import android.view.View
import android.view.ViewGroup
import android.widget.Toast
import androidx.fragment.app.Fragment
import androidx.lifecycle.lifecycleScope
import androidx.recyclerview.widget.LinearLayoutManager
import androidx.recyclerview.widget.RecyclerView
import com.packagewatcher.app.databinding.FragmentStationSelectBinding
import com.packagewatcher.app.databinding.ItemStationBinding
import com.packagewatcher.app.models.StationInfo
import kotlinx.coroutines.launch

class StationSelectFragment : Fragment() {

    private var _binding: FragmentStationSelectBinding? = null
    private val binding get() = _binding!!

    private var selectedStationId: String? = null

    override fun onCreateView(
        inflater: LayoutInflater, container: ViewGroup?, savedInstanceState: Bundle?
    ): View {
        _binding = FragmentStationSelectBinding.inflate(inflater, container, false)
        return binding.root
    }

    override fun onViewCreated(view: View, savedInstanceState: Bundle?) {
        super.onViewCreated(view, savedInstanceState)

        val recycler: RecyclerView = binding.stationRecyclerView
        recycler.layoutManager = LinearLayoutManager(requireContext())

        // Show loading, hide list until data arrives
        binding.loadingIndicator.visibility = View.VISIBLE
        binding.stationRecyclerView.visibility = View.GONE

        lifecycleScope.launch {
            try {
                val stations = RetrofitClient.api.getStations()
                binding.loadingIndicator.visibility = View.GONE
                binding.stationRecyclerView.visibility = View.VISIBLE
                recycler.adapter = StationAdapter(stations) { station ->
                    selectedStationId = station.station_id
                    binding.confirmButton.isEnabled = true
                }
            } catch (e: Exception) {
                binding.loadingIndicator.visibility = View.GONE
                Toast.makeText(requireContext(), "${"\u52A0\u8F7D\u5DE5\u4F4D\u5931\u8D25"}: ${e.message}", Toast.LENGTH_LONG).show()
            }
        }

        binding.confirmButton.setOnClickListener {
            selectedStationId?.let { station ->
                parentFragmentManager.beginTransaction()
                    .replace(R.id.container, ScanFragment.newInstance(station))
                    .commit()
            }
        }
    }

    override fun onDestroyView() {
        super.onDestroyView()
        _binding = null
    }
}

class StationAdapter(
    private val stations: List<StationInfo>,
    private val onSelect: (StationInfo) -> Unit
) : RecyclerView.Adapter<StationAdapter.ViewHolder>() {

    private var selectedPosition = RecyclerView.NO_POSITION

    class ViewHolder(val binding: ItemStationBinding) : RecyclerView.ViewHolder(binding.root)

    override fun onCreateViewHolder(parent: ViewGroup, viewType: Int): ViewHolder {
        val binding = ItemStationBinding.inflate(LayoutInflater.from(parent.context), parent, false)
        return ViewHolder(binding)
    }

    override fun onBindViewHolder(holder: ViewHolder, position: Int) {
        val station = stations[position]
        holder.binding.stationNameText.text = "\uD83D\uDDA5\uFE0F ${station.station_id}"
        holder.binding.stationInfoText.text = "${"\u6444\u50CF\u5934"}#${position} ${"\u00B7 \u706F"}${station.light_port}"

        val isSelected = position == selectedPosition
        holder.binding.stationCard.setBackgroundResource(
            if (isSelected) R.drawable.card_bg_selected else R.drawable.card_bg_normal
        )
        holder.binding.stationCheckmark.visibility = if (isSelected) View.VISIBLE else View.INVISIBLE

        holder.binding.stationCard.setOnClickListener {
            val oldPos = selectedPosition
            selectedPosition = holder.bindingAdapterPosition
            notifyItemChanged(oldPos)
            notifyItemChanged(selectedPosition)
            onSelect(station)
        }
    }

    override fun getItemCount() = stations.size
}