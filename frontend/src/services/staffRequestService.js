
import API from "./api";

// Get all staff requests
export const getStaffRequests = async () => {
  const response = await API.get("/staff-requests/");
  return response.data;
};

// Get staff request by ID
export const getStaffRequestById = async (id) => {
  const response = await API.get(`/staff-requests/${id}`);
  return response.data;
};

// Create staff request
export const createStaffRequest = async (requestData) => {
  const response = await API.post("/staff-requests/", requestData);
  return response.data;
};

// Update staff request
export const updateStaffRequest = async (id, requestData) => {
  const response = await API.put(`/staff-requests/${id}`, requestData);
  return response.data;
};

// Delete staff request
export const deleteStaffRequest = async (id) => {
  const response = await API.delete(`/staff-requests/${id}`);
  return response.data;
};
