package com.packagewatcher.app

import android.os.Bundle
import android.os.Handler
import android.os.Looper
import android.view.LayoutInflater
import android.view.View
import android.view.ViewGroup
import android.widget.Button
import android.widget.TextView
import android.widget.Toast
import androidx.fragment.app.Fragment
import androidx.lifecycle.lifecycleScope
import com.packagewatcher.app.models.*
import kotlinx.coroutines.launch

class RecordingFragment : Fragment() {

    private lateinit var stationId: String
    private lateinit var trackingNo: String
    private lateinit var stationBadgeText: TextView
    private lateinit var trackingNoText: TextView
    private lateinit var timerText: TextView
    private var elapsedSeconds = 0
    private val handler = Handler(Looper.getMainLooper())
    private val timerRunnable = object : Runnable {
        override fun run() {
            elapsedSeconds++
            val min = elapsedSeconds / 60
            val sec = elapsedSeconds % 60
            timerText.text = String.format("%02d:%02d", min, sec)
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
    ): View = inflater.inflate(R.layout.fragment_recording, container, false)

    override fun onViewCreated(view: View, savedInstanceState: Bundle?) {
        super.onViewCreated(view, savedInstanceState)
        stationBadgeText = view.findViewById(R.id.stationBadgeText)
        trackingNoText = view.findViewById(R.id.trackingNoText)
        timerText = view.findViewById(R.id.timerText)

        stationBadgeText.text = stationId
        trackingNoText.text = trackingNo
        handler.post(timerRunnable)

        view.findViewById<Button>(R.id.stopButton).setOnClickListener {
            stopRecording()
        }
    }

    private fun stopRecording() {
        lifecycleScope.launch {
            try {
                val resp = RetrofitClient.api.stop(StopRequest(stationId, trackingNo))
                if (resp.status == "done") {
                    handler.removeCallbacks(timerRunnable)
                    Toast.makeText(requireContext(), "录制完成", Toast.LENGTH_SHORT).show()
                    parentFragmentManager.popBackStack()
                }
            } catch (e: Exception) {
                Toast.makeText(requireContext(), "停止失败: ${e.message}", Toast.LENGTH_SHORT).show()
            }
        }
    }

    override fun onDestroyView() {
        super.onDestroyView()
        handler.removeCallbacks(timerRunnable)
    }
}