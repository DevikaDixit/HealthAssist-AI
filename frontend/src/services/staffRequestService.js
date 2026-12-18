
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

// Create a new staff request
export const createStaffRequest = async (requestData) => {
  const response = await API.post("/staff-requests/", requestData);
  return response.data;
};

// Update a staff request
export const updateStaffRequest = async (id, requestData) => {
  const response = await API.put(`/staff-requests/${id}`, requestData);
  return response.data;
};

// Resolve a staff request and save the resolution note
export const resolveStaffRequest = async (id, resolutionNote) => {
  const response = await API.patch(
    `/staff-requests/${id}/resolve`,
    null,
    {
      params: {
        resolution_note: resolutionNote
      }
    }
  );

  return response.data;
};

// Delete a staff request
export const deleteStaffRequest = async (id) => {
  const response = await API.delete(`/staff-requests/${id}`);
  return response.data;
};
