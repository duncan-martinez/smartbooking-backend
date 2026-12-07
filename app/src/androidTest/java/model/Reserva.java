package com.smartbooking.app.model;

public class Reserva {
    private int id;
    private String usuario;
    private String fecha;
    private String hora_inicio;
    private String hora_fin;
    private String motivo;
    private String estado;

    // Getters
    public int getId() { return id; }
    public String getFecha() { return fecha; }
    public String getHoraInicio() { return hora_inicio; }
    public String getHoraFin() { return hora_fin; }
    public String getMotivo() { return motivo; }
    public String getEstado() { return estado; }
}