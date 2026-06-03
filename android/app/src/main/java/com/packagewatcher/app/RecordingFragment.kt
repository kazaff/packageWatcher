package com.packagewatcher.app

import android.os.Bundle
import android.os.Handler
import android.os.Looper
import android.view.LayoutInflater
import android.view.View
import android.view.ViewGroup
import android.widget.Toast
import androidx.fragment.app.Fragment
import androidx.lifecycle.lifecycleScope
import com.packagewatcher.app.databinding.FragmentRecordingBinding
import com.packagewatcher.app.models.*
import kotlinx.coroutines.launch

class RecordingFragment : Fragment() {

    private var _binding: FragmentRecordingBinding? = null
    private val binding get() = _binding!!

    private lateinit var stationId: String
    private lateinit var trackingNo: String
    private var elapsedSeconds = 0
    private val handler = Handler(Looper.getMainLooper())
    private val timerRunnable = object : Runnable {
        override fun run() {
            elapsedSeconds++
            val min = elapsedSeconds / 60
            val sec = elapsedSeconds % 60
            binding.timerText.text = String.format("%02d:%02d", min, sec)
            handler.postDelayed(this, 1000)
        }
    }

    companion object {
        private const val ARG_STATION_ID = "station_id"
        private const val ARG_TRACKING_NO = "tracking_no"
        fun newInstance(stationId: String, trackingNo: String) = RecordingFragment().apply {
            arguments = Bundle().apply {
                putString(ARG_STATION_ID, stationId)
                putString(ARG_TRACKING_NO, trackingNo)
            }
        }
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        stationId = arguments?.getString(ARG_STATION_ID) ?: ""
        trackingNo = arguments?.getString(ARG_TRACKING_NO) ?: ""
    }

    override fun onCreateView(
        inflater: LayoutInflater, container: ViewGroup?, savedInstanceState: Bundle?
    ): View {
        _binding = FragmentRecordingBinding.inflate(inflater, container, false)
        return binding.root
    }

    override fun onViewCreated(view: View, savedInstanceState: Bundle?) {
        super.onViewCreated(view, savedInstanceState)
        binding.stationBadgeText.text = stationId
        binding.trackingNoText.text = trackingNo
        handler.post(timerRunnable)
        binding.stopButton.setOnClickListener { stopRecording() }
    }

    private fun stopRecording() {
        lifecycleScope.launch {
            try {
                val resp = RetrofitClient.api.stop(StopRequest(stationId, trackingNo))
                if (resp.status == "done") {
                    handler.removeCallbacks(timerRunnable)
                    Toast.makeText(requireContext(), "\u5F55\u5236\u5B8C\u6210", Toast.LENGTH_SHORT).show()
                    parentFragmentManager.beginTransaction()
                        .replace(R.id.container, ScanFragment.newInstance(stationId))
                        .commit()
                }
            } catch (e: Exception) {
                Toast.makeText(requireContext(), "\u505C\u6B62\u5931\u8D25: ${e.message}", Toast.LENGTH_SHORT).show()
            }
        }
    }

    override fun onDestroyView() {
        super.onDestroyView()
        handler.removeCallbacks(timerRunnable)
        _binding = null
    }
}