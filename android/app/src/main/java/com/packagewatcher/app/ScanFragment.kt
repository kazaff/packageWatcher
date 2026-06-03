package com.packagewatcher.app

import android.Manifest
import android.content.pm.PackageManager
import android.os.Bundle
import android.view.LayoutInflater
import android.view.View
import android.view.ViewGroup
import android.widget.Toast
import androidx.activity.result.contract.ActivityResultContracts
import androidx.camera.core.CameraSelector
import androidx.camera.core.ImageAnalysis
import androidx.camera.core.ImageProxy
import androidx.camera.core.Preview
import androidx.camera.lifecycle.ProcessCameraProvider
import androidx.core.content.ContextCompat
import androidx.fragment.app.Fragment
import androidx.lifecycle.lifecycleScope
import com.google.mlkit.vision.barcode.BarcodeScanning
import com.google.mlkit.vision.barcode.common.Barcode
import com.google.mlkit.vision.common.InputImage
import com.packagewatcher.app.databinding.FragmentScanBinding
import com.packagewatcher.app.models.*
import kotlinx.coroutines.launch

class ScanFragment : Fragment() {

    private var _binding: FragmentScanBinding? = null
    private val binding get() = _binding!!

    private lateinit var stationId: String
    private var barcodeDetected = false

    private val cameraPermissionLauncher = registerForActivityResult(
        ActivityResultContracts.RequestPermission()
    ) { granted ->
        if (granted) startCamera()
        else Toast.makeText(requireContext(), "需要摄像头权限才能扫描快递单号", Toast.LENGTH_LONG).show()
    }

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
    ): View {
        _binding = FragmentScanBinding.inflate(inflater, container, false)
        return binding.root
    }

    override fun onViewCreated(view: View, savedInstanceState: Bundle?) {
        super.onViewCreated(view, savedInstanceState)
        binding.stationBadgeText.text = stationId
        resetUI()

        binding.backArrow.setOnClickListener {
            parentFragmentManager.beginTransaction()
                .replace(R.id.container, StationSelectFragment())
                .commit()
        }

        requestCameraAndStart()
    }

    private fun requestCameraAndStart() {
        if (ContextCompat.checkSelfPermission(requireContext(), Manifest.permission.CAMERA)
            == PackageManager.PERMISSION_GRANTED
        ) startCamera()
        else cameraPermissionLauncher.launch(Manifest.permission.CAMERA)
    }

    private fun resetUI() {
        barcodeDetected = false
        binding.resultCard.visibility = View.GONE
        binding.resultText.text = ""
        binding.actionButton.text = getString(R.string.start_recording)
        binding.actionButton.isEnabled = false
        binding.actionButton.setOnClickListener(null)
    }

    private fun startCamera() {
        val cameraProviderFuture = ProcessCameraProvider.getInstance(requireContext())
        cameraProviderFuture.addListener({
            bindCameraUseCases(cameraProviderFuture.get())
        }, ContextCompat.getMainExecutor(requireContext()))
    }

    private fun bindCameraUseCases(cameraProvider: ProcessCameraProvider) {
        val preview = Preview.Builder().build().also {
            it.setSurfaceProvider(binding.scanPreview.surfaceProvider)
        }
        val imageAnalysis = ImageAnalysis.Builder()
            .setBackpressureStrategy(ImageAnalysis.STRATEGY_KEEP_ONLY_LATEST)
            .build()
            .also {
                it.setAnalyzer(ContextCompat.getMainExecutor(requireContext())) { imageProxy ->
                    scanBarcode(imageProxy)
                }
            }
        try {
            cameraProvider.unbindAll()
            cameraProvider.bindToLifecycle(this, CameraSelector.DEFAULT_BACK_CAMERA, preview, imageAnalysis)
        } catch (e: Exception) {
            Toast.makeText(requireContext(), "摄像头启动失败: ${e.message}", Toast.LENGTH_LONG).show()
        }
    }

    private fun scanBarcode(imageProxy: ImageProxy) {
        if (barcodeDetected) { imageProxy.close(); return }
        val mediaImage = imageProxy.image
        if (mediaImage == null) { imageProxy.close(); return }
        val inputImage = InputImage.fromMediaImage(mediaImage, imageProxy.imageInfo.rotationDegrees)
        val scanner = BarcodeScanning.getClient()
        scanner.process(inputImage)
            .addOnSuccessListener { barcodes ->
                for (barcode in barcodes) {
                    barcode.rawValue?.let { raw ->
                        barcodeDetected = true
                        onTrackingNumberDetected(raw)
                        return@addOnSuccessListener
                    }
                }
            }
            .addOnCompleteListener { imageProxy.close() }
    }

    private fun onTrackingNumberDetected(trackingNo: String) {
        binding.resultCard.visibility = View.VISIBLE
        binding.resultText.text = trackingNo
        lifecycleScope.launch {
            try {
                val resp = RetrofitClient.api.check(CheckRequest(trackingNo))
                when (resp.status) {
                    "new" -> {
                        binding.actionButton.text = getString(R.string.start_recording)
                        binding.actionButton.isEnabled = true
                        binding.actionButton.setOnClickListener { startRecording(trackingNo) }
                    }
                    "recording" -> {
                        binding.actionButton.text = getString(R.string.stop_recording)
                        binding.actionButton.isEnabled = true
                        binding.actionButton.setOnClickListener { stopRecording(trackingNo) }
                    }
                    "done" -> {
                        binding.actionButton.text = getString(R.string.restart_recording)
                        binding.actionButton.isEnabled = true
                        binding.actionButton.setOnClickListener { startRecording(trackingNo) }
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
                resetUI()
                barcodeDetected = false
            } catch (e: Exception) {
                Toast.makeText(requireContext(), "停止失败: ${e.message}", Toast.LENGTH_SHORT).show()
            }
        }
    }

    override fun onDestroyView() {
        super.onDestroyView()
        _binding = null
    }
}
