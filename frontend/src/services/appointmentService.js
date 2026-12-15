
import API from "./api";

// Get all appointments
export const getAppointments = async () => {
  const response = await API.get("/appointments/");
  return response.data;
};

// Get appointment by ID
export const getAppointmentById = async (id) => {
  const response = await API.get(`/appointments/${id}`);
  return response.data;
};

// Create appointment
export const createAppointment = async (appointmentData) => {
  const response = await API.post("/appointments/", appointmentData);
  return response.data;
};

// Update appointment
export const updateAppointment = async (id, appointmentData) => {
  const response = await API.put(`/appointments/${id}`, appointmentData);
  return response.data;
};

// Delete appointment
export const deleteAppointment = async (id) => {
  const response = await API.delete(`/appointments/${id}`);
  return response.data;
};
