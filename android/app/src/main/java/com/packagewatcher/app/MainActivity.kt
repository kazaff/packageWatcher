package com.packagewatcher.app

import android.os.Bundle
import androidx.appcompat.app.AppCompatActivity
import com.packagewatcher.app.databinding.ActivityMainBinding

class MainActivity : AppCompatActivity() {
    private lateinit var binding: ActivityMainBinding

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        binding = ActivityMainBinding.inflate(layoutInflater)
        setContentView(binding.root)

        if (savedInstanceState == null) {
            supportFragmentManager.beginTransaction()
                .replace(R.id.container, StationSelectFragment())
                .commit()
        }
    }

    @Suppress("DEPRECATION")
    override fun onBackPressed() {
        val current = supportFragmentManager.findFragmentById(R.id.container)
        if (current is StationSelectFragment) {
            super.onBackPressed()
        } else {
            supportFragmentManager.beginTransaction()
                .replace(R.id.container, StationSelectFragment())
                .commit()
        }
    }
}
