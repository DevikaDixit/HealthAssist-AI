
import API from "./api";

// Get all healthcare services
export const getHealthcareServices = async () => {
  const response = await API.get("/services/");
  return response.data;
};

// Get healthcare service by ID
export const getHealthcareServiceById = async (id) => {
  const response = await API.get(`/services/${id}`);
  return response.data;
};

// Create healthcare service
export const createHealthcareService = async (serviceData) => {
  const response = await API.post("/services/", serviceData);
  return response.data;
};

// Update healthcare service
export const updateHealthcareService = async (id, serviceData) => {
  const response = await API.put(`/services/${id}`, serviceData);
  return response.data;
};

// Delete healthcare service
export const deleteHealthcareService = async (id) => {
  const response = await API.delete(`/services/${id}`);
  return response.data;
};
