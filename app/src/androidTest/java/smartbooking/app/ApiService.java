package com.smartbooking.app.api;

import com.smartbooking.app.model.Usuario;
import com.smartbooking.app.model.Reserva;
import java.util.List;
import retrofit2.Call;
import retrofit2.http.GET;
import retrofit2.http.Header;

public interface ApiService {
    @GET("api/perfil/")
    Call<Usuario> obtenerPerfil(@Header("Authorization") String token);

    @GET("api/reservas/")
    Call<List<Reserva>> obtenerReservas(@Header("Authorization") String token);
}