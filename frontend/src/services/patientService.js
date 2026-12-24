
import API from "./api";

// Get all patients
export const getPatients = async () => {
  const response = await API.get("/patients/");
  return response.data;
};

// Get patient by ID
export const getPatientById = async (id) => {
  const response = await API.get(`/patients/${id}`);
  return response.data;
};

// Create patient
export const createPatient = async (patientData) => {
  const response = await API.post("/patients/", patientData);
  return response.data;
};

// Update patient
export const updatePatient = async (id, patientData) => {
  const response = await API.put(`/patients/${id}`, patientData);
  return response.data;
};

// Delete patient
export const deletePatient = async (id) => {
  const response = await API.delete(`/patients/${id}`);
  return response.data;
};

// Get aggregate patient count without exposing patient records.
export const getPatientCount = async () =>
  (await API.get("/patients/count")).data;