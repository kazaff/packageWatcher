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
import com.packagewatcher.app.models.*
import kotlinx.coroutines.launch

class ScanFragment : Fragment() {

    private lateinit var stationId: String
    private lateinit var stationBadgeText: TextView
    private lateinit var resultCard: LinearLayout
    private lateinit var resultText: TextView
    private lateinit var actionButton: Button

    companion object {
        private const val ARG_STATION_ID = "station_id"
        fun newInstance(stationId: String) = ScanFragment().apply {
            arguments = Bundle().apply { putString(ARG_STATION_ID, stationId) }
        }
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        stationId = arguments?.getString(ARG_STATION_ID) ?: ""
    }

    override fun onCreateView(
        inflater: LayoutInflater, container: ViewGroup?, savedInstanceState: Bundle?
    ): View = inflater.inflate(R.layout.fragment_scan, container, false)

    override fun onViewCreated(view: View, savedInstanceState: Bundle?) {
        super.onViewCreated(view, savedInstanceState)
        stationBadgeText = view.findViewById(R.id.stationBadgeText)
        resultCard = view.findViewById(R.id.resultCard)
        resultText = view.findViewById(R.id.resultText)
        actionButton = view.findViewById(R.id.actionButton)

        stationBadgeText.text = stationId

        // TODO: Integrate CameraX + ML Kit Barcode Scanning
        // For now, placeholder: manual tracking number entry for testing
        view.findViewById<View>(R.id.scanPreview).setOnClickListener {
            onTrackingNumberDetected("SF1234567890")
        }
    }

    private fun onTrackingNumberDetected(trackingNo: String) {
        resultCard.visibility = View.VISIBLE
        resultText.text = trackingNo
        lifecycleScope.launch {
            try {
                val resp = RetrofitClient.api.check(CheckRequest(trackingNo))
                when (resp.status) {
                    "new" -> {
                        actionButton.text = getString(R.string.start_recording)
                        actionButton.isEnabled = true
                        actionButton.setOnClickListener { startRecording(trackingNo) }
                    }
                    "recording" -> {
                        actionButton.text = getString(R.string.stop_recording)
                        actionButton.isEnabled = true
                        actionButton.setOnClickListener { stopRecording(trackingNo) }
                    }
                    "done" -> {
                        actionButton.text = getString(R.string.restart_recording)
                        actionButton.isEnabled = true
                        actionButton.setOnClickListener { startRecording(trackingNo) }
                    }
                }
            } catch (e: Exception) {
                Toast.makeText(requireContext(), "查询失败: ${e.message}", Toast.LENGTH_SHORT).show()
            }
        }
    }

    private fun startRecording(trackingNo: String) {
        lifecycleScope.launch {
            try {
                val resp = RetrofitClient.api.start(StartRequest(stationId, trackingNo))
                if (resp.status == "recording") {
                    parentFragmentManager.beginTransaction()
                        .replace(R.id.container, RecordingFragment.newInstance(stationId, trackingNo))
                        .addToBackStack(null)
                        .commit()
                }
            } catch (e: Exception) {
                Toast.makeText(requireContext(), "启动失败: ${e.message}", Toast.LENGTH_SHORT).show()
            }
        }
    }

    private fun stopRecording(trackingNo: String) {
        lifecycleScope.launch {
            try {
                RetrofitClient.api.stop(StopRequest(stationId, trackingNo))
                Toast.makeText(requireContext(), "录制已停止", Toast.LENGTH_SHORT).show()
            } catch (e: Exception) {
                Toast.makeText(requireContext(), "停止失败: ${e.message}", Toast.LENGTH_SHORT).show()
            }
        }
    }
}