import api from "./api";

const saveUserSession = (userData) => {
  localStorage.setItem("access_token", userData.access_token);
  localStorage.setItem("user", JSON.stringify(userData));

  return userData;
};

export const loginUser = async (email, password) => {
  const response = await api.post("/auth/login", {
    email: email.trim().toLowerCase(),
    password,
  });

  return saveUserSession(response.data);
};

export const registerUser = async (name, email, phone, password) => {
  const response = await api.post("/auth/register", {
    name: name.trim(),
    email: email.trim().toLowerCase(),
    phone: phone.trim() || null,
    password,
  });

  return saveUserSession(response.data);
};

export const logoutUser = () => {
  localStorage.removeItem("access_token");
  localStorage.removeItem("user");
};

export const getLoggedInUser = () => {
  const user = localStorage.getItem("user");
  return user ? JSON.parse(user) : null;
};