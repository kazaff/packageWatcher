package com.packagewatcher.app

import android.os.Bundle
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

class ScanFragment : Fragment() {

    private lateinit var stationId: String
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
        resultText = view.findViewById(R.id.resultText)
        actionButton = view.findViewById(R.id.actionButton)

        // TODO: Integrate CameraX + ML Kit Barcode Scanning
        // For now, placeholder: manual tracking number entry for testing
        view.findViewById<View>(R.id.scanPreview).setOnClickListener {
            // Simulated barcode scan result
            onTrackingNumberDetected("SF1234567890")
        }
    }

    private fun onTrackingNumberDetected(trackingNo: String) {
        resultText.text = "识别结果: $trackingNo"
        lifecycleScope.launch {
            try {
                val resp = RetrofitClient.api.check(CheckRequest(trackingNo))
                when (resp.status) {
                    "new" -> {
                        actionButton.text = "开启录制"
                        actionButton.isEnabled = true
                        actionButton.setOnClickListener { startRecording(trackingNo) }
                    }
                    "recording" -> {
                        actionButton.text = "停止录制"
                        actionButton.isEnabled = true
                        actionButton.setOnClickListener { stopRecording(trackingNo) }
                    }
                    "done" -> {
                        actionButton.text = "重新录制"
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

