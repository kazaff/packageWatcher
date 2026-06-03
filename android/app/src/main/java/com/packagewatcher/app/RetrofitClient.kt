package com.packagewatcher.app

import retrofit2.Retrofit
import retrofit2.converter.gson.GsonConverterFactory

object RetrofitClient {
    // BACKEND_HOST set in build.gradle.kts:
    //   192.168.1.168 for LDPlayer (host LAN IP)
    //   10.0.2.2       for Android Virtual Device (AVD)
    private val BASE_URL = "http://${BuildConfig.BACKEND_HOST}:8888/"

    val api: ApiService by lazy {
        Retrofit.Builder()
            .baseUrl(BASE_URL)
            .addConverterFactory(GsonConverterFactory.create())
            .build()
            .create(ApiService::class.java)
    }
}