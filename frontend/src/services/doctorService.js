
import API from "./api";

// Get all doctors
export const getDoctors = async () => {
  const response = await API.get("/doctors/");
  return response.data;
};

// Get doctor by ID
export const getDoctorById = async (id) => {
  const response = await API.get(`/doctors/${id}`);
  return response.data;
};

// Check doctor availability for a particular date and time
export const checkDoctorAvailability = async (
  doctorId,
  appointmentDate
) => {
  const response = await API.get(
    `/doctors/${doctorId}/availability`,
    {
      params: {
        appointment_date: appointmentDate,
      },
    }
  );

  return response.data;
};

// Create doctor
export const createDoctor = async (doctorData) => {
  const response = await API.post("/doctors/", doctorData);
  return response.data;
};

// Update doctor
export const updateDoctor = async (id, doctorData) => {
  const response = await API.put(`/doctors/${id}`, doctorData);
  return response.data;
};

// Delete doctor
export const deleteDoctor = async (id) => {
  const response = await API.delete(`/doctors/${id}`);
  return response.data;
};
