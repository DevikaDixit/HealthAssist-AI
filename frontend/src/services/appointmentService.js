
import api from "./api";

// Get all appointments
export const getAppointments = async () => {
  const response = await api.get("/appointments/");
  return response.data;
};

// Get appointment by ID
export const getAppointmentById = async (id) => {
  const response = await api.get(`/appointments/${id}`);
  return response.data;
};

// Create appointment
export const createAppointment = async (appointmentData) => {
  const response = await api.post("/appointments/", appointmentData);
  return response.data;
};

// Update appointment
export const updateAppointment = async (id, appointmentData) => {
  const response = await api.put(`/appointments/${id}`, appointmentData);
  return response.data;
};

// Delete appointment
export const deleteAppointment = async (id) => {
  const response = await api.delete(`/appointments/${id}`);
  return response.data;
};

export const updateAppointmentStatus = async (appointmentId, status) => {
  const response = await api.patch(
    `/appointments/${appointmentId}/status`,
    { status }
  );

  return response.data;
};