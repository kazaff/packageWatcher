package com.packagewatcher.app

import com.packagewatcher.app.models.*
import retrofit2.http.Body
import retrofit2.http.GET
import retrofit2.http.POST
import retrofit2.http.Query

interface ApiService {
    @GET("api/stations")
    suspend fun getStations(): List<StationInfo>

    @POST("api/check")
    suspend fun check(@Body req: CheckRequest): CheckResponse

    @POST("api/start")
    suspend fun start(@Body req: StartRequest): StartResponse

    @POST("api/stop")
    suspend fun stop(@Body req: StopRequest): StopResponse

    @GET("api/trackings")
    suspend fun getTrackings(
        @Query("q") query: String? = null,
        @Query("page") page: Int = 1,
        @Query("size") size: Int = 20
    ): TrackingListResponse
}
