
import api from "./api";

// =====================================
// SAVE USER SESSION
// =====================================

const saveUserSession = (userData) => {
  localStorage.setItem("user", JSON.stringify(userData));
  return userData;
};


// =====================================
// LOGIN USER
// =====================================

export const loginUser = async (email, password) => {

  const response = await api.post("/auth/login", {
    email: email.trim().toLowerCase(),
    password,
  });

  // 1. Save JWT persistently
  localStorage.setItem(
    "access_token",
    response.data.access_token
  );

  // 2. Fetch authenticated user information
  const userResponse = await api.get("/auth/me");

  // 3. Save user information
  saveUserSession(userResponse.data);

  // 4. Return authenticated user
  return userResponse.data;
};


// =====================================
// REGISTER USER
// =====================================

export const registerUser = async (
  name,
  email,
  phone,
  password
) => {

  const response = await api.post("/auth/register", {
    name: name.trim(),
    email: email.trim().toLowerCase(),
    phone: phone.trim() || null,
    password,
  });

  // Save token if registration returns one
  if (response.data.access_token) {

    localStorage.setItem(
      "access_token",
      response.data.access_token
    );

    // Fetch authenticated user
    const userResponse = await api.get("/auth/me");

    saveUserSession(userResponse.data);

    return userResponse.data;
  }

  return response.data;
};


// =====================================
// LOGOUT USER
// =====================================

export const logoutUser = () => {
  localStorage.removeItem("access_token");
  localStorage.removeItem("user");
};


// =====================================
// GET LOGGED-IN USER
// =====================================

export const getLoggedInUser = () => {

  try {

    const user = localStorage.getItem("user");

    return user ? JSON.parse(user) : null;

  } catch (error) {

    localStorage.removeItem("user");

    return null;
  }
};
