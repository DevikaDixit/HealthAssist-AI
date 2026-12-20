
import { useState, useEffect } from "react";
import {
  LayoutDashboard,
  CalendarDays,
  Users,
  MessageCircle,
  Stethoscope,
  Menu,
  X,
  HeartPulse,
  Clock,
  UserRound,
  ArrowRight,
  Plus,
  Trash2,
  Send,
  Bot
} from "lucide-react";

import {
  getPatients,
  getPatientById,
  updatePatient
} from "./services/patientService";
import {
  getDoctors,
  checkDoctorAvailability
} from "./services/doctorService";
import {
  getAppointments,
  createAppointment,
  updateAppointment,
  deleteAppointment
} from "./services/appointmentService";
import {
  getStaffRequests,
  createStaffRequest,
  resolveStaffRequest
} from "./services/staffRequestService";
import {
  getHealthcareServices
} from "./services/healthcareService";

import "./App.css";
import API from "./services/api";

function App() {
  const [activePage, setActivePage] = useState("Dashboard");
  const [menuOpen, setMenuOpen] = useState(false);

  // API data states
  const [patients, setPatients] = useState([]);
  // Patient information states
  const [patientSearch, setPatientSearch] = useState("");
  const [selectedPatient, setSelectedPatient] = useState(null);
  const [patientDetailsLoading, setPatientDetailsLoading] = useState(false);
  const [patientDetailsError, setPatientDetailsError] = useState("");
  // Patient edit states
  const [isEditingPatient, setIsEditingPatient] = useState(false);
  const [patientEditForm, setPatientEditForm] = useState({
    name: "",
    email: "",
    phone: ""
  });
  const [patientUpdateLoading, setPatientUpdateLoading] = useState(false);
  const [patientUpdateMessage, setPatientUpdateMessage] = useState("");
  const [patientUpdateError, setPatientUpdateError] = useState("");
  const [doctors, setDoctors] = useState([]);
  const [doctorSearch, setDoctorSearch] = useState("");
  const [specializationFilter, setSpecializationFilter] = useState("All");
  // Doctor availability checker states
  const [selectedDoctor, setSelectedDoctor] = useState("");
  const [selectedAppointmentDate, setSelectedAppointmentDate] = useState("");
  const [availabilityResult, setAvailabilityResult] = useState(null);
  const [availabilityLoading, setAvailabilityLoading] = useState(false);
  const [availabilityError, setAvailabilityError] = useState("");
  const specializations = [
  ...new Set(doctors.map((doctor) => doctor.specialization).filter(Boolean))
];

const filteredDoctors = doctors.filter((doctor) => {
  const matchesSearch = doctor.name
    .toLowerCase()
    .includes(doctorSearch.toLowerCase());

  const matchesSpecialization =
    specializationFilter === "All" ||
    doctor.specialization === specializationFilter;

  return matchesSearch && matchesSpecialization;
});


  const [appointments, setAppointments] = useState([]);
  const [staffRequests, setStaffRequests] = useState([]);
  // Staff Escalation states
  const [staffRequestQuery, setStaffRequestQuery] = useState("");
  const [staffRequestPatient, setStaffRequestPatient] = useState("");
  const [staffRequestFilter, setStaffRequestFilter] = useState("pending");
  const [staffRequestLoading, setStaffRequestLoading] = useState(false);
  const [staffRequestError, setStaffRequestError] = useState("");
  const [staffRequestMessage, setStaffRequestMessage] = useState("");
  const [resolvingRequestId, setResolvingRequestId] = useState(null);
  const [resolutionNotes, setResolutionNotes] = useState({});
  const [healthcareServices, setHealthcareServices] = useState([]);
  // Healthcare Services filters
  const [serviceSearch, setServiceSearch] = useState("");
  const [departmentFilter, setDepartmentFilter] = useState("All");
  const [serviceAvailabilityFilter, setServiceAvailabilityFilter] = useState("All");
  // Healthcare Services departments
const serviceDepartments = [
  ...new Set(
    healthcareServices
      .map((service) => service.department)
      .filter(Boolean)
  )
];

// Filter Healthcare Services
const filteredHealthcareServices = healthcareServices.filter(
  (service) => {
    const matchesSearch =
      service.name?.toLowerCase().includes(serviceSearch.toLowerCase()) ||
      service.description?.toLowerCase().includes(serviceSearch.toLowerCase());

    const matchesDepartment =
      departmentFilter === "All" ||
      service.department === departmentFilter;

    const matchesAvailability =
      serviceAvailabilityFilter === "All" ||
      (serviceAvailabilityFilter === "Available" && service.available) ||
      (serviceAvailabilityFilter === "Unavailable" && !service.available);

    return (
      matchesSearch &&
      matchesDepartment &&
      matchesAvailability
    );
  }
);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  // Appointment management states
  const [showBookingForm, setShowBookingForm] = useState(false);
  const [bookingLoading, setBookingLoading] = useState(false);
  const [cancellingId, setCancellingId] = useState(null);
  const [reschedulingId, setReschedulingId] = useState(null);
  const [rescheduleDate, setRescheduleDate] = useState("");
  const [rescheduleLoading, setRescheduleLoading] = useState(false);
  const [appointmentMessage, setAppointmentMessage] = useState("");
  const [appointmentError, setAppointmentError] = useState("");

  // NEW: Appointment filter state
  const [appointmentFilter, setAppointmentFilter] = useState("All");
  const [selectedAppointmentDoctor, setSelectedAppointmentDoctor] = useState("");

  const [formData, setFormData] = useState({
    patient_id: "",
    doctor_id: "",
    appointment_date: ""
  });

// AI Assistant chat states
const [chatMessages, setChatMessages] = useState([
  {
    sender: "ai",
    text: "Hello! Welcome to HealthAssist AI. How can I help you today?"
  }
]);

const [chatInput, setChatInput] = useState("");
const [chatLoading, setChatLoading] = useState(false);

// AI appointment booking session
const [chatSessionId, setChatSessionId] = useState(
  () => `healthassist-${Date.now()}-${Math.random().toString(36).slice(2)}`
);

// Patient identification
const [requiresPatientIdentification, setRequiresPatientIdentification] =
  useState(false);

const [identificationForm, setIdentificationForm] = useState({
  patient_id: "",
  email: ""
});

const [identificationLoading, setIdentificationLoading] = useState(false);
const [identificationError, setIdentificationError] = useState("");

  // Fetch dashboard data
  useEffect(() => {
    
    const fetchDashboardData = async () => {
      try {
        const [
          patientData,
          doctorData,
          appointmentData,
          staffRequestData,
          healthcareServiceData
        ] = await Promise.all([
          getPatients(),
          getDoctors(),
          getAppointments(),
          getStaffRequests(),
          getHealthcareServices()
        ]);

        setPatients(patientData);
        setDoctors(doctorData);
        setAppointments(appointmentData);
        setStaffRequests(staffRequestData);
        setHealthcareServices(healthcareServiceData);

      } catch (err) {
        console.error("Error fetching dashboard data:", err);
        setError("Unable to load dashboard data. Please check your backend.");
      } finally {
        setLoading(false);
      }
    };


    fetchDashboardData();
  }, []);

  // Calculate pending staff requests
  const pendingRequests = staffRequests.filter(
    (request) => request.status?.toLowerCase() === "pending"
  ).length;

  // NEW: Filter and sort appointments
  
const filteredAppointments = appointments
  .filter((appointment) => {
    const appointmentDate = new Date(appointment.appointment_date);
    const now = new Date();

    if (Number.isNaN(appointmentDate.getTime())) {
      return false;
    }

    // Filter by selected doctor
    if (
      selectedAppointmentDoctor &&
      appointment.doctor_id !== Number(selectedAppointmentDoctor)
    ) {
      return false;
    }

    if (appointmentFilter === "Upcoming") {
      return appointmentDate >= now;
    }

    if (appointmentFilter === "Previous") {
      return appointmentDate < now;
    }

    return true;
  })
  .sort((a, b) => {
    const dateA = new Date(a.appointment_date);
    const dateB = new Date(b.appointment_date);

    if (appointmentFilter === "Previous") {
      return dateB - dateA;
    }

    return dateA - dateB;
  });


  // Appointment filter counts
  const upcomingCount = appointments.filter(
    (appointment) =>
      new Date(appointment.appointment_date) >= new Date()
  ).length;

  const previousCount = appointments.filter(
    (appointment) =>
      new Date(appointment.appointment_date) < new Date()
  ).length;

  const menuItems = [
  { name: "Dashboard", icon: LayoutDashboard },
  { name: "Appointments", icon: CalendarDays },
  { name: "Doctors", icon: Stethoscope },
  { name: "Healthcare Services", icon: HeartPulse },
  { name: "Patients", icon: Users },
  { name: "Staff Escalation", icon: MessageCircle },
  { name: "AI Assistant", icon: MessageCircle }
];

  // Navigate between pages
  const navigateTo = (page) => {
    setActivePage(page);
    setMenuOpen(false);
    setAppointmentMessage("");
    setAppointmentError("");
  };

  // Reusable empty/loading/error state
  const renderTableMessage = (message) => (
    <div className="table-message">{message}</div>
  );

  // Refresh appointments
  const refreshAppointments = async () => {
    const data = await getAppointments();
    setAppointments(data);
  };

  // Refresh staff requests from the backend
const refreshStaffRequests = async () => {
  const data = await getStaffRequests();
  setStaffRequests(data);
};

// Submit a new patient query for staff assistance
const handleSubmitStaffRequest = async (event) => {
  event.preventDefault();

  setStaffRequestError("");
  setStaffRequestMessage("");

  const query = staffRequestQuery.trim();

  if (!query) {
    setStaffRequestError("Please enter your query.");
    return;
  }

  try {
    setStaffRequestLoading(true);

    const requestData = {
      query
    };

    // Patient selection is optional
    if (staffRequestPatient) {
      requestData.patient_id = Number(staffRequestPatient);
    }

    await createStaffRequest(requestData);
    await refreshStaffRequests();

    setStaffRequestQuery("");
    setStaffRequestPatient("");
    setStaffRequestMessage(
      "Your request has been submitted successfully."
    );
    setStaffRequestFilter("pending");
  } catch (err) {
    console.error("Error submitting staff request:", err);

    setStaffRequestError(
      err.response?.data?.detail ||
      "Unable to submit your request. Please try again."
    );
  } finally {
    setStaffRequestLoading(false);
  }
};

// Resolve a pending request
const handleResolveStaffRequest = async (requestId) => {
  const note = (resolutionNotes[requestId] || "").trim();

  if (!note) {
    setStaffRequestError(
      "Please enter a resolution note before resolving this request."
    );
    setStaffRequestMessage("");
    return;
  }

  setStaffRequestError("");
  setStaffRequestMessage("");

  try {
    setResolvingRequestId(requestId);

    await resolveStaffRequest(requestId, note);
    await refreshStaffRequests();

    setResolutionNotes((previousNotes) => ({
      ...previousNotes,
      [requestId]: ""
    }));

    setStaffRequestMessage("Request marked as resolved successfully.");
  } catch (err) {
    console.error("Error resolving staff request:", err);

    setStaffRequestError(
      err.response?.data?.detail ||
      "Unable to resolve this request. Please try again."
    );
  } finally {
    setResolvingRequestId(null);
  }
};

// Format staff request creation date
const formatStaffRequestDate = (date) => {
  if (!date) return "Not available";

  const parsedDate = new Date(date);

  if (Number.isNaN(parsedDate.getTime())) {
    return "Invalid date";
  }

  return parsedDate.toLocaleString("en-IN", {
    day: "2-digit",
    month: "short",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
    hour12: true
  });
};

  // Handle booking form input
  const handleFormChange = (event) => {
    const { name, value } = event.target;

    setFormData((previousData) => ({
      ...previousData,
      [name]: value
    }));
  };
  // Check doctor availability
const handleCheckDoctorAvailability = async (event) => {
  event.preventDefault();

  setAvailabilityResult(null);
  setAvailabilityError("");

  if (!selectedDoctor || !selectedAppointmentDate) {
    setAvailabilityError(
      "Please select a doctor and appointment date."
    );
    return;
  }

  const appointmentDate = new Date(selectedAppointmentDate);

  if (Number.isNaN(appointmentDate.getTime())) {
    setAvailabilityError("Please select a valid date and time.");
    return;
  }

  if (appointmentDate <= new Date()) {
    setAvailabilityError(
      "Please select a future appointment date and time."
    );
    return;
  }

  try {
    setAvailabilityLoading(true);

    const result = await checkDoctorAvailability(
      Number(selectedDoctor),
      appointmentDate.toISOString()
    );

    setAvailabilityResult(result);
  } catch (err) {
    console.error("Error checking doctor availability:", err);

    setAvailabilityError(
      err.response?.data?.detail ||
      "Unable to check availability. Please try again."
    );
  } finally {
    setAvailabilityLoading(false);
  }
};

  // Book appointment
  const handleBookAppointment = async (event) => {
    event.preventDefault();

    setAppointmentMessage("");
    setAppointmentError("");

    if (
      !formData.patient_id ||
      !formData.doctor_id ||
      !formData.appointment_date
    ) {
      setAppointmentError("Please fill in all appointment details.");
      return;
    }

    try {
      setBookingLoading(true);

      const appointmentData = {
        patient_id: Number(formData.patient_id),
        doctor_id: Number(formData.doctor_id),
        appointment_date: new Date(
          formData.appointment_date
        ).toISOString()
      };

      await createAppointment(appointmentData);
      await refreshAppointments();

      setAppointmentMessage("Appointment booked successfully!");

      setFormData({
        patient_id: "",
        doctor_id: "",
        appointment_date: ""
      });

      setShowBookingForm(false);
    } catch (err) {
      console.error("Error booking appointment:", err);

      setAppointmentError(
        err.response?.data?.detail ||
        "Unable to book appointment. Please try again."
      );
    } finally {
      setBookingLoading(false);
    }
  };

  // Cancel appointment
  const handleCancelAppointment = async (appointmentId) => {
    const confirmed = window.confirm(
      "Are you sure you want to cancel this appointment?"
    );

    if (!confirmed) return;

    setAppointmentMessage("");
    setAppointmentError("");

    try {
      setCancellingId(appointmentId);

      await deleteAppointment(appointmentId);
      await refreshAppointments();

      setAppointmentMessage("Appointment cancelled successfully!");
    } catch (err) {
      console.error("Error cancelling appointment:", err);

      setAppointmentError(
        err.response?.data?.detail ||
        "Unable to cancel appointment. Please try again."
      );
    } finally {
      setCancellingId(null);
    }
  };

  // Convert appointment date to datetime-local format
  const toDateTimeLocal = (date) => {
    if (!date) return "";

    const parsedDate = new Date(date);

    if (Number.isNaN(parsedDate.getTime())) {
      return "";
    }

    const localDate = new Date(
      parsedDate.getTime() - parsedDate.getTimezoneOffset() * 60000
    );

    return localDate.toISOString().slice(0, 16);
  };

  // Open rescheduling form
  const startRescheduling = (appointment) => {
    setAppointmentMessage("");
    setAppointmentError("");
    setReschedulingId(appointment.id);
    setRescheduleDate(toDateTimeLocal(appointment.appointment_date));
  };

  // Save new appointment date and time
  const handleRescheduleAppointment = async (event, appointment) => {
    event.preventDefault();

    setAppointmentMessage("");
    setAppointmentError("");

    if (!rescheduleDate) {
      setAppointmentError("Please select a new appointment date and time.");
      return;
    }

    const newDate = new Date(rescheduleDate);

    if (Number.isNaN(newDate.getTime())) {
      setAppointmentError("Please enter a valid appointment date and time.");
      return;
    }

    if (newDate <= new Date()) {
      setAppointmentError("Please select a future date and time.");
      return;
    }

    try {
      setRescheduleLoading(true);

      await updateAppointment(appointment.id, {
        patient_id: appointment.patient_id,
        doctor_id: appointment.doctor_id,
        appointment_date: newDate.toISOString(),
        status: appointment.status || "pending"
      });

      await refreshAppointments();

      setAppointmentMessage("Appointment rescheduled successfully!");
      setReschedulingId(null);
      setRescheduleDate("");
    } catch (err) {
      console.error("Error rescheduling appointment:", err);

      setAppointmentError(
        err.response?.data?.detail ||
        "Unable to reschedule appointment. Please try again."
      );
    } finally {
      setRescheduleLoading(false);
    }
  };

  // Format appointment date
  const formatAppointmentDate = (date) => {
    if (!date) return "Not available";

    const parsedDate = new Date(date);

    if (Number.isNaN(parsedDate.getTime())) {
      return "Invalid date";
    }

    return parsedDate.toLocaleString("en-IN", {
      day: "2-digit",
      month: "short",
      year: "numeric",
      hour: "2-digit",
      minute: "2-digit",
      hour12: true
    });
  };

  // Generate demonstration AI Assistant responses
  const generateAssistantReply = (message) => {
    const query = message.toLowerCase();

    // Emergency detection
    const emergencyKeywords = [
      "chest pain",
      "difficulty breathing",
      "cannot breathe",
      "can't breathe",
      "severe bleeding",
      "unconscious",
      "stroke",
      "seizure",
      "emergency"
    ];

    if (emergencyKeywords.some((word) => query.includes(word))) {
      return "This may be a medical emergency. Please seek immediate medical assistance. If you are in India, call 112 or contact your nearest emergency department. Do not wait for a chatbot response. I cannot assess or diagnose your condition.";
    }

    // Appointment assistance
    if (
      query.includes("book") ||
      query.includes("appointment")
    ) {
      return "I can help you with appointment information. You can book an appointment using our Appointment Management page. Please visit the Appointments section to select a patient, doctor and appointment date.";
    }

    // Doctor information
    if (
      query.includes("doctor") ||
      query.includes("specialist") ||
      query.includes("cardiologist") ||
      query.includes("cardiology")
    ) {
      let matchingDoctors = doctors.filter(
        (doctor) => doctor.available
      );

      if (
        query.includes("cardiologist") ||
        query.includes("cardiology")
      ) {
        matchingDoctors = matchingDoctors.filter(
          (doctor) =>
            doctor.specialization?.toLowerCase().includes("cardiology")
        );
      }

      if (matchingDoctors.length === 0) {
        return "There are currently no matching doctors marked as available in our records. Please contact hospital reception for assistance.";
      }

      const doctorList = matchingDoctors
        .map(
          (doctor) =>
            `${doctor.name} - ${doctor.specialization}`
        )
        .join("\n");

      return `Here are the doctors currently marked as available in our records:\n\n${doctorList}\n\nYou can visit the Doctors page to see more information.`;
    }

    // Appointment cancellation and rescheduling
    if (
      query.includes("cancel") ||
      query.includes("reschedule")
    ) {
      return "You can manage your existing appointments through the Appointment Management page. You can view and cancel appointments there. Rescheduling through the chatbot will be added in a later development stage.";
    }

    // Patient information
    if (
      query.includes("patient") ||
      query.includes("medical record") ||
      query.includes("patient details")
    ) {
      return "Patient information is available only through an authenticated and authorized workflow. Please contact patient administration if you need help accessing or correcting your records.";
    }

    // Billing assistance
    if (
      query.includes("billing") ||
      query.includes("payment") ||
      query.includes("bill")
    ) {
      return "For billing and payment-related questions, your request should be handled by the hospital billing department.";
    }

    // Medical safety
    if (
      query.includes("report") ||
      query.includes("diagnosis") ||
      query.includes("medicine") ||
      query.includes("prescription")
    ) {
      return "I cannot interpret medical reports, diagnose conditions or recommend prescription medicines. Please contact a qualified healthcare professional for assistance.";
    }

    // Hospital information
    if (
      query.includes("hospital hours") ||
      query.includes("working hours") ||
      query.includes("opening hours")
    ) {
      return "Hospital working hours have not yet been configured in our verified hospital information database. Please contact hospital reception for accurate information.";
    }

    // Greeting
    if (
      query.includes("hello") ||
      query.includes("hi") ||
      query.includes("hey")
    ) {
      return "Hello! I'm your HealthAssist AI assistant. I can help with appointment information, available doctors and general healthcare service queries. How can I assist you?";
    }

    return "I'm here to help with appointments, doctor information and general hospital services. Could you please provide a little more detail? For medical concerns, please contact a qualified healthcare professional.";
  };

  // Send chat message
// Send message to the Groq-powered backend AI agent
const handleSendMessage = async (event) => {
  event.preventDefault();

  const message = chatInput.trim();

  if (!message || chatLoading) return;

  setChatMessages((previousMessages) => [
    ...previousMessages,
    {
      sender: "user",
      text: message
    }
  ]);

  setChatInput("");
  setChatLoading(true);

  try {
    const response = await API.post("/ai/chat", {
      message: message,
      session_id: chatSessionId
    });

    const data = response.data;

    const assistantReply =
      data?.reply ||
      "I couldn't generate a response. Please try again.";

    if (data?.requires_identification) {
      setRequiresPatientIdentification(true);
    }

    setChatMessages((previousMessages) => [
      ...previousMessages,
      {
         sender: "ai",
    text: assistantReply,
    bookingStatus: data?.booking_status || null,
    reschedulingStatus: data?.rescheduling_status || null,
    cancellationStatus: data?.cancellation_status || null,
    actionId: data?.action_id || null
      }
    ]);

  } catch (err) {
    console.error("AI Chat Error:", err);

    const errorMessage =
      err.response?.data?.detail ||
      "Unable to connect to the AI assistant. Please try again.";

    setChatMessages((previousMessages) => [
      ...previousMessages,
      {
        sender: "ai",
        text: errorMessage
      }
    ]);

  } finally {
    setChatLoading(false);
  }
};

// Identify patient before using AI appointment booking
const handleIdentifyPatient = async (event) => {
  event.preventDefault();

  setIdentificationError("");

  if (
    !identificationForm.patient_id ||
    !identificationForm.email.trim()
  ) {
    setIdentificationError(
      "Please enter your patient ID and registered email."
    );
    return;
  }

  try {
    setIdentificationLoading(true);

    const response = await API.post("/ai/identify-patient", {
      session_id: chatSessionId,
      patient_id: Number(identificationForm.patient_id),
      email: identificationForm.email.trim()
    });

    if (response.data?.session_id) {
      setChatSessionId(response.data.session_id);
    }

    setRequiresPatientIdentification(false);

    setIdentificationForm({
      patient_id: "",
      email: ""
    });

    setChatMessages((previousMessages) => [
      ...previousMessages,
      {
        sender: "ai",
        text:
          response.data?.message ||
          "Patient identification successful. Please send your appointment booking request again."
      }
    ]);

  } catch (err) {
    console.error("Patient identification error:", err);

    setIdentificationError(
      err.response?.data?.detail ||
      "Patient identification failed. Please check your details."
    );

  } finally {
    setIdentificationLoading(false);
  }
};
// Confirm AI appointment booking
const handleConfirmAIBooking = async (actionId) => {
  if (!actionId || chatLoading) return;

  try {
    setChatLoading(true);

    const response = await API.post("/ai/confirm-booking", {
      session_id: chatSessionId,
      action_id: actionId
    });

    const data = response.data;

    const successMessage =
      data?.message ||
      data?.reply ||
      `Appointment booked successfully! Appointment ID: ${
        data?.appointment_id || "Created"
      }`;

    setChatMessages((previousMessages) => [
      ...previousMessages,
      {
        sender: "ai",
        text: successMessage
      }
    ]);

    await refreshAppointments();

  } catch (err) {
    console.error("AI booking confirmation error:", err);

    const errorMessage =
      err.response?.data?.detail ||
      "Unable to confirm this appointment. Please try again.";

    setChatMessages((previousMessages) => [
      ...previousMessages,
      {
        sender: "ai",
        text: errorMessage
      }
    ]);

  } finally {
    setChatLoading(false);
  }
};

const handleConfirmAIAction = async (actionId, actionType) => {
  if (!actionId || chatLoading) return;

  try {
    setChatLoading(true);

    const response = await API.post("/ai/confirm-action", {
      session_id: chatSessionId,
      action_id: actionId
    });

    const data = response.data;

    setChatMessages((previousMessages) => [
      ...previousMessages,
      {
        sender: "ai",
        text:
          data?.message ||
          `Your appointment ${actionType} was successful.`
      }
    ]);

    await refreshAppointments();

  } catch (err) {
    console.error(
      `AI ${actionType} confirmation error:`,
      err
    );

    const errorMessage =
      err.response?.data?.detail ||
      `Unable to ${actionType} your appointment. Please try again.`;

    setChatMessages((previousMessages) => [
      ...previousMessages,
      {
        sender: "ai",
        text: errorMessage
      }
    ]);

  } finally {
    setChatLoading(false);
  }
};

// Open patient edit form
const handleEditPatient = () => {
  if (!selectedPatient) return;

  setPatientEditForm({
    name: selectedPatient.name || "",
    email: selectedPatient.email || "",
    phone: selectedPatient.phone || ""
  });

  setIsEditingPatient(true);
  setPatientUpdateMessage("");
  setPatientUpdateError("");
};

// Handle patient edit form changes
const handlePatientEditChange = (event) => {
  const { name, value } = event.target;

  setPatientEditForm((previousData) => ({
    ...previousData,
    [name]: value
  }));
};

// Save updated patient information
const handleUpdatePatient = async (event) => {
  event.preventDefault();

  setPatientUpdateMessage("");
  setPatientUpdateError("");

  if (!patientEditForm.name.trim() || !patientEditForm.email.trim()) {
    setPatientUpdateError("Name and email are required.");
    return;
  }

  try {
    setPatientUpdateLoading(true);

    const updatedData = {
      name: patientEditForm.name.trim(),
      email: patientEditForm.email.trim(),
      phone: patientEditForm.phone.trim() || null
    };

    const updatedPatient = await updatePatient(
      selectedPatient.id,
      updatedData
    );

    // Update the patient list
    setPatients((previousPatients) =>
      previousPatients.map((patient) =>
        patient.id === updatedPatient.id
          ? updatedPatient
          : patient
      )
    );

    // Update the selected patient details
    setSelectedPatient(updatedPatient);

    setIsEditingPatient(false);
    setPatientUpdateMessage("Patient information updated successfully!");
  } catch (err) {
    console.error("Error updating patient:", err);

    setPatientUpdateError(
      err.response?.data?.detail ||
      "Unable to update patient information. Please try again."
    );
  } finally {
    setPatientUpdateLoading(false);
  }
};
  // Patients page
  
// Patients page
const renderPatientsPage = () => {
  const filteredPatients = patients.filter((patient) => {
    const search = patientSearch.toLowerCase();

    return (
      patient.name?.toLowerCase().includes(search) ||
      patient.email?.toLowerCase().includes(search) ||
      patient.phone?.toLowerCase().includes(search) ||
      String(patient.id).includes(search)
    );
  });

  const patientAppointments = selectedPatient
    ? appointments
        .filter(
          (appointment) =>
            Number(appointment.patient_id) ===
            Number(selectedPatient.id)
        )
        .sort(
          (a, b) =>
            new Date(b.appointment_date) -
            new Date(a.appointment_date)
        )
    : [];

  return (
    <div className="management-section">
      <div className="page-heading">
        <div>
          <h2>Patient Management</h2>
          <p>
            Search patients, view their details and check appointment history.
          </p>
        </div>

        <div className="record-count">
          <Users size={18} />
          {loading ? "Loading..." : `${patients.length} Patients`}
        </div>
      </div>

      {/* Patient Search */}
      <div className="doctor-filter-panel">
        <div className="doctor-search-box">
          <input
            type="text"
            placeholder="Search by patient name, email, phone or ID..."
            value={patientSearch}
            onChange={(event) => {
              setPatientSearch(event.target.value);
              setSelectedPatient(null);
              setPatientDetailsError("");
            }}
          />
        </div>
      </div>

      {/* Patient List */}
      <div className="table-panel">
        {loading ? (
          renderTableMessage("Loading patient records...")
        ) : error ? (
          renderTableMessage(error)
        ) : filteredPatients.length === 0 ? (
          renderTableMessage("No matching patients found.")
        ) : (
          <div className="table-wrapper">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Patient ID</th>
                  <th>Name</th>
                  <th>Email</th>
                  <th>Phone</th>
                  <th>Action</th>
                </tr>
              </thead>

              <tbody>
                {filteredPatients.map((patient) => (
                  <tr key={patient.id}>
                    <td>#{patient.id}</td>

                    <td className="primary-cell">
                      {patient.name}
                    </td>

                    <td>{patient.email}</td>
                    <td>{patient.phone}</td>

                    <td>
                      <button
                        type="button"
                        className="book-button"
                        onClick={() =>
                          handleSelectPatient(patient.id)
                        }
                      >
                        View Details
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Selected Patient Details */}
      {patientDetailsLoading && (
        <div className="table-panel">
          {renderTableMessage("Loading patient details...")}
        </div>
      )}

      {patientDetailsError && (
        <div className="appointment-alert error-alert">
          {patientDetailsError}
        </div>
      )}

      {selectedPatient && (
        <>
          <div className="patient-details-panel">
            <div className="page-heading">
              <div>
                <h3>Patient Details</h3>
                <p>Registered patient information.</p>
              </div>

              <span className="status-badge available">
                Patient #{selectedPatient.id}
              </span>
            </div>

            <div className="patient-details-grid">
              <div>
                <span>Full Name</span>
                <strong>{selectedPatient.name}</strong>
              </div>

              <div>
                <span>Email Address</span>
                <strong>{selectedPatient.email}</strong>
              </div>

              <div>
                <span>Phone Number</span>
                <strong>{selectedPatient.phone}</strong>
              </div>

              <div>
                <span>Patient ID</span>
                <strong>#{selectedPatient.id}</strong>
              </div>
            </div>
          </div>
          {/* Edit Patient Button */}
          <div className="patient-edit-actions">
            {!isEditingPatient && (
              <button
                type="button"
                className="book-button"
                onClick={handleEditPatient}
              >
                Edit Patient Information
              </button>
            )}
          </div>

          {/* Update Messages */}
          {patientUpdateMessage && (
            <div className="appointment-alert success-alert">
              {patientUpdateMessage}
            </div>
          )}

          {patientUpdateError && (
            <div className="appointment-alert error-alert">
              {patientUpdateError}
            </div>
          )}

          {/* Patient Edit Form */}
          {isEditingPatient && (
            <div className="patient-edit-form">
              <h3>Edit Patient Information</h3>

              <form onSubmit={handleUpdatePatient}>
                <div className="form-group">
                  <label htmlFor="edit-patient-name">Patient Name</label>
                  <input
                    type="text"
                    id="edit-patient-name"
                    name="name"
                    value={patientEditForm.name}
                    onChange={handlePatientEditChange}
                    required
                  />
                </div>

                <div className="form-group">
                  <label htmlFor="edit-patient-email">Email Address</label>
                  <input
                    type="email"
                    id="edit-patient-email"
                    name="email"
                    value={patientEditForm.email}
                    onChange={handlePatientEditChange}
                    required
                  />
                </div>

                <div className="form-group">
                  <label htmlFor="edit-patient-phone">Phone Number</label>
                  <input
                    type="tel"
                    id="edit-patient-phone"
                    name="phone"
                    value={patientEditForm.phone}
                    onChange={handlePatientEditChange}
                  />
                </div>

                <div className="patient-edit-buttons">
                  <button
                    type="submit"
                    className="book-button"
                    disabled={patientUpdateLoading}
                  >
                    {patientUpdateLoading ? "Saving..." : "Save Changes"}
                  </button>

                  <button
                    type="button"
                    className="reschedule-button"
                    onClick={() => {
                      setIsEditingPatient(false);
                      setPatientUpdateError("");
                      setPatientUpdateMessage("");
                    }}
                    disabled={patientUpdateLoading}
                  >
                    Cancel
                  </button>
                </div>
              </form>
            </div>
          )}

          {/* Patient Appointment History */}
          <div className="table-panel patient-history-panel">
            <div className="page-heading">
              <div>
                <h3>Appointment History</h3>
                <p>
                  Appointments associated with this patient.
                </p>
              </div>

              <div className="record-count">
                <CalendarDays size={18} />
                {patientAppointments.length} Appointments
              </div>
            </div>

            {patientAppointments.length === 0 ? (
              renderTableMessage(
                "No appointment history found for this patient."
              )
            ) : (
              <div className="table-wrapper">
                <table className="data-table">
                  <thead>
                    <tr>
                      <th>Appointment ID</th>
                      <th>Doctor</th>
                      <th>Specialization</th>
                      <th>Date and Time</th>
                      <th>Status</th>
                    </tr>
                  </thead>

                  <tbody>
                    {patientAppointments.map((appointment) => {
                      const doctor = doctors.find(
                        (item) =>
                          Number(item.id) ===
                          Number(appointment.doctor_id)
                      );

                      return (
                        <tr key={appointment.id}>
                          <td>#{appointment.id}</td>

                          <td className="primary-cell">
                            {doctor?.name || "Unknown Doctor"}
                          </td>

                          <td>
                            {doctor?.specialization || "Not available"}
                          </td>

                          <td>
                            {formatAppointmentDate(
                              appointment.appointment_date
                            )}
                          </td>

                          <td>
                            <span
                              className={`status-badge ${
                                appointment.status?.toLowerCase() ===
                                "cancelled"
                                  ? "unavailable"
                                  : "available"
                              }`}
                            >
                              {appointment.status || "Pending"}
                            </span>
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </>
      )}
    </div>
  );
};


  // Doctors page
  
const renderDoctorsPage = () => (
  <div className="management-section">
    <div className="page-heading">
      <div>
        <h2>Doctor Management</h2>
        <p>Search doctors and check their current availability.</p>
      </div>

      <div className="record-count">
        <Stethoscope size={18} />
        {loading ? "Loading..." : `${filteredDoctors.length} Doctors`}
      </div>
    </div>

    {/* Doctor Search and Filter */}
    <div className="doctor-filter-panel">
      <div className="doctor-search-box">
        <input
          type="text"
          placeholder="Search doctor by name..."
          value={doctorSearch}
          onChange={(e) => setDoctorSearch(e.target.value)}
        />
      </div>

      <div className="doctor-specialization-filter">
        <select
          value={specializationFilter}
          onChange={(e) => setSpecializationFilter(e.target.value)}
        >
          <option value="All">All Specializations</option>

          {specializations.map((specialization) => (
            <option key={specialization} value={specialization}>
              {specialization}
            </option>
          ))}
        </select>
      </div>
    </div>

    {/* Doctor Availability Checker */}
    <div className="doctor-availability-panel">
      <div className="availability-heading">
        <h3>Check Doctor Availability</h3>
        <p>
          Select a doctor and appointment date to check availability.
        </p>
      </div>

      <form
        className="availability-form"
        onSubmit={handleCheckDoctorAvailability}
      >
        <div className="form-group">
          <label htmlFor="availability-doctor">
            Select Doctor
          </label>

          <select
            id="availability-doctor"
            value={selectedDoctor}
            onChange={(event) => {
              setSelectedDoctor(event.target.value);
              setAvailabilityResult(null);
              setAvailabilityError("");
            }}
            required
          >
            <option value="">Choose a doctor</option>

            {doctors.map((doctor) => (
              <option key={doctor.id} value={doctor.id}>
                {doctor.name} - {doctor.specialization}
              </option>
            ))}
          </select>
        </div>

        <div className="form-group">
          <label htmlFor="availability-date">
            Appointment Date and Time
          </label>

          <input
            type="datetime-local"
            id="availability-date"
            value={selectedAppointmentDate}
            min={toDateTimeLocal(new Date())}
            onChange={(event) => {
              setSelectedAppointmentDate(event.target.value);
              setAvailabilityResult(null);
              setAvailabilityError("");
            }}
            required
          />
        </div>

        <button
          type="submit"
          className="book-button"
          disabled={availabilityLoading || loading}
        >
          {availabilityLoading
            ? "Checking..."
            : "Check Availability"}
        </button>
      </form>

      {availabilityError && (
        <div className="appointment-alert error-alert">
          {availabilityError}
        </div>
      )}

      {availabilityResult && (
        <div
          className={`availability-result ${
            availabilityResult.available
              ? "available"
              : "unavailable"
          }`}
        >
          <h4>
            {availabilityResult.available
              ? "Doctor is Available"
              : "Doctor is Not Available"}
          </h4>

          <p>
            {availabilityResult.message ||
              (availabilityResult.available
                ? "The selected doctor is available for this slot."
                : "The selected doctor is not available for this slot.")}
          </p>

          <p>
            <strong>Doctor:</strong>{" "}
            {availabilityResult.doctor_name ||
              doctors.find(
                (doctor) =>
                  doctor.id === Number(selectedDoctor)
              )?.name}
          </p>

          <p>
            <strong>Appointment:</strong>{" "}
            {formatAppointmentDate(
              availabilityResult.appointment_date ||
              new Date(selectedAppointmentDate).toISOString()
            )}
          </p>
        </div>
      )}
    </div>


    <div className="table-panel">
      {loading
        ? renderTableMessage("Loading doctor records...")
        : error
        ? renderTableMessage(error)
        : doctors.length === 0
        ? renderTableMessage("No doctors registered yet.")
        : filteredDoctors.length === 0
        ? renderTableMessage("No doctors match your search or filter.")
        : (
          <div className="table-wrapper">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Doctor ID</th>
                  <th>Name</th>
                  <th>Specialization</th>
                  <th>Availability</th>
                  <th>Total Appointments</th>
                  <th>Action</th>
                </tr>
              </thead>

              <tbody>
                {filteredDoctors.map((doctor) => {
                const doctorAppointments = appointments.filter(
                  (appointment) =>
                    appointment.doctor_id === doctor.id &&
                    appointment.status?.toLowerCase() !== "cancelled"
                );

                return (
                  <tr key={doctor.id}>
                    <td>#{doctor.id}</td>

                    <td className="primary-cell">
                      {doctor.name}
                    </td>

                    <td>{doctor.specialization}</td>

                    <td>
                      <span
                        className={`status-badge ${
                          doctor.available ? "available" : "unavailable"
                        }`}
                      >
                        {doctor.available ? "Available" : "Unavailable"}
                      </span>
                    </td>

                    <td>{doctorAppointments.length}</td>

                    <td>
                      <button
                        type="button"
                        className="book-button"
                        onClick={() => {
                          setSelectedAppointmentDoctor(String(doctor.id));
                          setAppointmentFilter("All");
                          setActivePage("Appointments");
                        }}
                      >
                        View Appointments
                      </button>
                    </td>
                  </tr>
                );
              })}
              </tbody>
            </table>
          </div>
        )}
    </div>
  </div>
);

  // Appointment Management page
  const renderAppointmentsPage = () => (
    <div className="management-section">
      <div className="page-heading">
        <div>
          <h2>Appointment Management</h2>
          <p>
            {selectedAppointmentDoctor
              ? `Appointments for ${
                  doctors.find(
                    (doctor) =>
                      doctor.id === Number(selectedAppointmentDoctor)
                  )?.name || "Selected Doctor"
                }`
              : "View, book and manage patient appointments."}
          </p>
          {selectedAppointmentDoctor && (
            <button
              type="button"
              className="reschedule-button"
              onClick={() => setSelectedAppointmentDoctor("")}
            >
              Show All Doctors' Appointments
            </button>
          )}
        </div>

        <div className="appointment-heading-actions">
          <div className="record-count">
            <CalendarDays size={18} />
            {loading ? "Loading..." : `${appointments.length} Appointments`}
          </div>

          <button
            className="book-button"
            onClick={() => {
              setShowBookingForm(!showBookingForm);
              setAppointmentMessage("");
              setAppointmentError("");
            }}
            disabled={loading || patients.length === 0 || doctors.length === 0}
          >
            <Plus size={18} />
            {showBookingForm ? "Close Form" : "Book Appointment"}
          </button>
        </div>
      </div>

      {appointmentMessage && (
        <div className="appointment-alert success-alert">
          {appointmentMessage}
        </div>
      )}

      {appointmentError && (
        <div className="appointment-alert error-alert">
          {appointmentError}
        </div>
      )}

      {/* Booking Form */}
      {showBookingForm && (
        <div className="booking-panel">
          <h3>Book a New Appointment</h3>
          <p>Enter the patient, doctor and appointment details.</p>

          <form onSubmit={handleBookAppointment}>
            <div className="booking-form-grid">
              <div className="form-group">
                <label htmlFor="patient_id">Select Patient</label>

                <select
                  id="patient_id"
                  name="patient_id"
                  value={formData.patient_id}
                  onChange={handleFormChange}
                  required
                >
                  <option value="">Choose a patient</option>

                  {patients.map((patient) => (
                    <option key={patient.id} value={patient.id}>
                      {patient.name} (ID: {patient.id})
                    </option>
                  ))}
                </select>
              </div>

              <div className="form-group">
                <label htmlFor="doctor_id">Select Doctor</label>

                <select
                  id="doctor_id"
                  name="doctor_id"
                  value={formData.doctor_id}
                  onChange={handleFormChange}
                  required
                >
                  <option value="">Choose a doctor</option>

                  {doctors.map((doctor) => (
                    <option
                      key={doctor.id}
                      value={doctor.id}
                      disabled={!doctor.available}
                    >
                      {doctor.name} - {doctor.specialization}
                      {!doctor.available ? " (Unavailable)" : ""}
                    </option>
                  ))}
                </select>
              </div>

              <div className="form-group">
                <label htmlFor="appointment_date">
                  Appointment Date and Time
                </label>

                <input
                  type="datetime-local"
                  id="appointment_date"
                  name="appointment_date"
                  value={formData.appointment_date}
                  onChange={handleFormChange}
                  min={toDateTimeLocal(new Date())}
                  required
                />
              </div>
            </div>

            <button
              type="submit"
              className="book-button"
              disabled={bookingLoading}
            >
              {bookingLoading ? "Booking..." : "Confirm Appointment"}
            </button>
          </form>
        </div>
      )}

      {/* NEW: Appointment Filter Tabs */}
      <div className="appointment-filter-tabs">
        {["All", "Upcoming", "Previous"].map((filter) => (
          <button
            key={filter}
            type="button"
            className={`appointment-filter-btn ${
              appointmentFilter === filter ? "active" : ""
            }`}
            onClick={() => setAppointmentFilter(filter)}
          >
            {filter === "All"
              ? "All Appointments"
              : `${filter} Appointments`}

            <span>
              {filter === "All"
                ? appointments.length
                : filter === "Upcoming"
                ? upcomingCount
                : previousCount}
            </span>
          </button>
        ))}
      </div>

      {/* Appointment Table */}
      <div className="table-panel">
        {loading
          ? renderTableMessage("Loading appointment records...")
          : error
          ? renderTableMessage(error)
          : filteredAppointments.length === 0
          ? renderTableMessage(
              appointmentFilter === "Upcoming"
                ? "No upcoming appointments found."
                : appointmentFilter === "Previous"
                ? "No previous appointments found."
                : "No appointments found. Book your first appointment!"
            )
          : (
            <div className="table-wrapper">
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Appointment ID</th>
                    <th>Patient</th>
                    <th>Doctor</th>
                    <th>Date & Time</th>
                    <th>Status</th>
                    <th>Action</th>
                  </tr>
                </thead>

                <tbody>
                  {filteredAppointments.map((appointment) => {
                    const patient = patients.find(
                      (item) => item.id === appointment.patient_id
                    );

                    const doctor = doctors.find(
                      (item) => item.id === appointment.doctor_id
                    );

                    const status = appointment.status || "Pending";

                    const statusClass = status
                      .toLowerCase()
                      .replace(/\s+/g, "-");

                    return (
                      <tr key={appointment.id}>
                        <td>#{appointment.id}</td>

                        <td>
                          <div className="primary-cell">
                            {patient?.name || `Patient #${appointment.patient_id}`}
                          </div>
                          <span className="secondary-cell">
                            ID: {appointment.patient_id}
                          </span>
                        </td>

                        <td>
                          <div className="primary-cell">
                            {doctor?.name || `Doctor #${appointment.doctor_id}`}
                          </div>
                          <span className="secondary-cell">
                            {doctor?.specialization || "Specialization unavailable"}
                          </span>
                        </td>

                        <td>
                          {formatAppointmentDate(appointment.appointment_date)}
                        </td>

                        <td>
                          <span className={`appointment-status ${statusClass}`}>
                            {status}
                          </span>
                        </td>

                        <td>
                          <button
                            className="cancel-button"
                            onClick={() =>
                              handleCancelAppointment(appointment.id)
                            }
                            disabled={cancellingId === appointment.id}
                          >
                            <Trash2 size={15} />
                            {cancellingId === appointment.id
                              ? "Cancelling..."
                              : "Cancel"}
                          </button>

                          <button
                            type="button"
                            className="reschedule-button"
                            onClick={() => {
                              if (reschedulingId === appointment.id) {
                                setReschedulingId(null);
                                setRescheduleDate("");
                              } else {
                                startRescheduling(appointment);
                              }
                            }}
                            disabled={
                              rescheduleLoading ||
                              cancellingId === appointment.id
                            }
                          >
                            {reschedulingId === appointment.id
                              ? "Close"
                              : "Reschedule"}
                          </button>

                          {reschedulingId === appointment.id && (
                            <form
                              className="reschedule-form"
                              onSubmit={(event) =>
                                handleRescheduleAppointment(event, appointment)
                              }
                            >
                              <label htmlFor={`reschedule-date-${appointment.id}`}>
                                New date and time
                              </label>

                              <input
                                type="datetime-local"
                                id={`reschedule-date-${appointment.id}`}
                                value={rescheduleDate}
                                min={toDateTimeLocal(new Date())}
                                onChange={(event) =>
                                  setRescheduleDate(event.target.value)
                                }
                                required
                              />

                              <button
                                type="submit"
                                className="save-reschedule-button"
                                disabled={rescheduleLoading}
                              >
                                {rescheduleLoading
                                  ? "Saving..."
                                  : "Save Changes"}
                              </button>
                            </form>
                          )}
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          )}
      </div>
    </div>
  );

// Healthcare Services page
const renderHealthcareServicesPage = () => (
  <div className="management-section">

    <div className="page-heading">
      <div>
        <h2>Healthcare Services</h2>
        <p>
          Explore healthcare services and their availability.
        </p>
      </div>

      <div className="record-count">
        <HeartPulse size={18} />
        {loading
          ? "Loading..."
          : `${filteredHealthcareServices.length} Services`}
      </div>
    </div>

    {/* Search and Filters */}
    <div className="healthcare-filter-panel">

      <div className="healthcare-search-box">
        <input
          type="text"
          placeholder="Search healthcare services..."
          value={serviceSearch}
          onChange={(event) =>
            setServiceSearch(event.target.value)
          }
        />
      </div>

      <div className="healthcare-filter">
        <select
          value={departmentFilter}
          onChange={(event) =>
            setDepartmentFilter(event.target.value)
          }
        >
          <option value="All">All Departments</option>

          {serviceDepartments.map((department) => (
            <option key={department} value={department}>
              {department}
            </option>
          ))}
        </select>
      </div>

      <div className="healthcare-filter">
        <select
          value={serviceAvailabilityFilter}
          onChange={(event) =>
            setServiceAvailabilityFilter(event.target.value)
          }
        >
          <option value="All">All Availability</option>
          <option value="Available">Available</option>
          <option value="Unavailable">Unavailable</option>
        </select>
      </div>

    </div>

    {/* Healthcare Service Cards */}
    {loading ? (
      <div className="table-panel">
        {renderTableMessage("Loading healthcare services...")}
      </div>
    ) : error ? (
      <div className="table-panel">
        {renderTableMessage(error)}
      </div>
    ) : filteredHealthcareServices.length === 0 ? (
      <div className="table-panel">
        {renderTableMessage(
          healthcareServices.length === 0
            ? "No healthcare services have been added yet."
            : "No services match your search or filters."
        )}
      </div>
    ) : (

      <div className="healthcare-services-grid">

        {filteredHealthcareServices.map((service) => (

          <div className="healthcare-service-card" key={service.id}>

            <div className="healthcare-service-icon">
              <HeartPulse size={28} />
            </div>

            <div className="healthcare-service-content">

              <div className="healthcare-service-heading">
                <h3>{service.name}</h3>

                <span
                  className={`status-badge ${
                    service.available
                      ? "available"
                      : "unavailable"
                  }`}
                >
                  {service.available
                    ? "Available"
                    : "Unavailable"}
                </span>
              </div>

              <p className="healthcare-department">
                {service.department}
              </p>

              <p className="healthcare-description">
                {service.description}
              </p>

              <div className="healthcare-service-footer">
                <span>Service ID: #{service.id}</span>
                <span>
                  {service.available
                    ? "Currently offered"
                    : "Currently unavailable"}
                </span>
              </div>

            </div>

          </div>

        ))}

      </div>
    )}

  </div>
);


// Staff Escalation page
const renderStaffEscalationPage = () => {
  const pendingStaffRequests = staffRequests.filter(
    (request) => request.status?.toLowerCase() === "pending"
  );

  const resolvedStaffRequests = staffRequests.filter(
    (request) => request.status?.toLowerCase() === "resolved"
  );

  const displayedStaffRequests =
    staffRequestFilter === "pending"
      ? pendingStaffRequests
      : resolvedStaffRequests;

  return (
    <div className="management-section">
      <div className="page-heading">
        <div>
          <h2>Staff Escalation</h2>
          <p>
            Submit patient queries and manage requests that need
            assistance from hospital staff.
          </p>
        </div>

        <div className="record-count">
          <MessageCircle size={18} />
          {staffRequests.length} Total Requests
        </div>
      </div>

      {/* Request summary */}
      <div className="stats-grid">
        <div className="stat-card">
          <div className="stat-icon blue">
            <MessageCircle />
          </div>
          <p>Total Requests</p>
          <h2>{staffRequests.length}</h2>
          <span>All submitted requests</span>
        </div>

        <div className="stat-card">
          <div className="stat-icon orange">
            <Clock />
          </div>
          <p>Pending Requests</p>
          <h2>{pendingStaffRequests.length}</h2>
          <span>Awaiting staff action</span>
        </div>

        <div className="stat-card">
          <div className="stat-icon green">
            <Users />
          </div>
          <p>Resolved Requests</p>
          <h2>{resolvedStaffRequests.length}</h2>
          <span>Completed requests</span>
        </div>
      </div>

      {/* Submit a new request */}
      <div className="booking-panel">
        <h3>Submit a Query</h3>
        <p>
          Enter the patient's query. The system will automatically
          assign it to the appropriate department.
        </p>

        <form onSubmit={handleSubmitStaffRequest}>
          <div className="form-group">
            <label htmlFor="staff-request-patient">
              Select Patient (Optional)
            </label>

            <select
              id="staff-request-patient"
              value={staffRequestPatient}
              onChange={(event) =>
                setStaffRequestPatient(event.target.value)
              }
            >
              <option value="">General query / No patient selected</option>

              {patients.map((patient) => (
                <option key={patient.id} value={patient.id}>
                  {patient.name} (ID: {patient.id})
                </option>
              ))}
            </select>
          </div>

          <div className="form-group">
            <label htmlFor="staff-request-query">
              Describe Your Query
            </label>

            <textarea
              id="staff-request-query"
              rows="4"
              placeholder="Example: I need help rescheduling my appointment..."
              value={staffRequestQuery}
              onChange={(event) =>
                setStaffRequestQuery(event.target.value)
              }
              required
            />
          </div>

          <button
            type="submit"
            className="book-button"
            disabled={staffRequestLoading}
          >
            <Send size={16} />
            {staffRequestLoading ? "Submitting..." : "Submit Request"}
          </button>
        </form>
      </div>

      {/* Feedback messages */}
      {staffRequestMessage && (
        <div className="appointment-alert success-alert">
          {staffRequestMessage}
        </div>
      )}

      {staffRequestError && (
        <div className="appointment-alert error-alert">
          {staffRequestError}
        </div>
      )}

      {/* Pending and resolved tabs */}
      <div className="appointment-filter-tabs">
        <button
          type="button"
          className={`appointment-filter-btn ${
            staffRequestFilter === "pending" ? "active" : ""
          }`}
          onClick={() => {
            setStaffRequestFilter("pending");
            setStaffRequestError("");
            setStaffRequestMessage("");
          }}
        >
          Pending Requests
          <span>{pendingStaffRequests.length}</span>
        </button>

        <button
          type="button"
          className={`appointment-filter-btn ${
            staffRequestFilter === "resolved" ? "active" : ""
          }`}
          onClick={() => {
            setStaffRequestFilter("resolved");
            setStaffRequestError("");
            setStaffRequestMessage("");
          }}
        >
          Resolved Requests
          <span>{resolvedStaffRequests.length}</span>
        </button>
      </div>

      {/* Request list */}
      <div className="table-panel">
        <div className="page-heading">
          <div>
            <h3>
              {staffRequestFilter === "pending"
                ? "Pending Staff Requests"
                : "Resolved Staff Requests"}
            </h3>
            <p>
              {displayedStaffRequests.length} request(s)
            </p>
          </div>

          <button
            type="button"
            className="reschedule-button"
            onClick={async () => {
              try {
                setStaffRequestError("");
                await refreshStaffRequests();
              } catch (err) {
                setStaffRequestError(
                  "Unable to refresh staff requests."
                );
              }
            }}
          >
            Refresh
          </button>
        </div>

        {loading ? (
          renderTableMessage("Loading staff requests...")
        ) : displayedStaffRequests.length === 0 ? (
          renderTableMessage(
            staffRequestFilter === "pending"
              ? "There are no pending staff requests."
              : "There are no resolved staff requests."
          )
        ) : (
          <div className="staff-request-list">
            {displayedStaffRequests.map((request) => {
              const patient = patients.find(
                (item) =>
                  Number(item.id) === Number(request.patient_id)
              );

              return (
                <div className="staff-request-card" key={request.id}>
                  <div className="staff-request-card-header">
                    <div>
                      <h3>Request #{request.id}</h3>
                      <p>
                        {patient
                          ? patient.name
                          : request.patient_id
                          ? `Patient #${request.patient_id}`
                          : "General Query"}
                      </p>
                    </div>

                    <span
                      className={`status-badge ${
                        request.status?.toLowerCase() === "resolved"
                          ? "available"
                          : "unavailable"
                      }`}
                    >
                      {request.status || "Pending"}
                    </span>
                  </div>

                  <div className="staff-request-details">
                    <p>
                      <strong>Department:</strong>{" "}
                      {request.department || "General Support"}
                    </p>

                    <p>
                      <strong>Submitted:</strong>{" "}
                      {formatStaffRequestDate(request.created_at)}
                    </p>

                    <p>
                      <strong>Patient ID:</strong>{" "}
                      {request.patient_id ?? "Not linked"}
                    </p>
                  </div>

                  <div className="staff-request-query">
                    <strong>Patient Query</strong>
                    <p>{request.query}</p>
                  </div>

                  {request.status?.toLowerCase() === "resolved" ? (
                    <div className="staff-resolution-note">
                      <strong>Resolution Note</strong>
                      <p>
                        {request.resolution_note ||
                          "No resolution note was provided."}
                      </p>
                    </div>
                  ) : (
                    <div className="staff-resolve-form">
                      <label htmlFor={`resolution-${request.id}`}>
                        Resolution Note
                      </label>

                      <textarea
                        id={`resolution-${request.id}`}
                        rows="3"
                        placeholder="Enter how this request was handled..."
                        value={resolutionNotes[request.id] || ""}
                        onChange={(event) =>
                          setResolutionNotes((previousNotes) => ({
                            ...previousNotes,
                            [request.id]: event.target.value
                          }))
                        }
                      />

                      <button
                        type="button"
                        className="book-button"
                        onClick={() =>
                          handleResolveStaffRequest(request.id)
                        }
                        disabled={resolvingRequestId === request.id}
                      >
                        {resolvingRequestId === request.id
                          ? "Resolving..."
                          : "Mark as Resolved"}
                      </button>
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        )}
      </div>
    </div>
  );
};


  // AI Assistant page
  const renderAIAssistant = () => (
    <div className="management-section">
      <div className="page-heading">
        <div>
          <h2>Healthcare AI Assistant</h2>
          <p>Get assistance with appointments, doctors and hospital services.</p>
        </div>

        <div className="chat-online-status">
          <span className="online-dot"></span>
          Online
        </div>
      </div>

      <div className="chat-container">
        <div className="chat-header">
          <div className="chat-avatar">
            <HeartPulse size={25} />
          </div>

          <div>
            <h3>HealthAssist AI</h3>
            <p>Your healthcare assistance assistant</p>
          </div>
        </div>

        <div className="chat-messages">
          {chatMessages.map((message, index) => (
            <div
              key={index}
              className={`chat-message ${
                message.sender === "user"
                  ? "user-message"
                  : "ai-message"
              }`}
            >
              {message.sender === "ai" && (
                <div className="message-avatar">
                  <Bot size={19} />
                </div>
              )}

              <div className="message-bubble">
  {message.text.split("\n").map((line, lineIndex) => (
    <div key={lineIndex}>
      {line || "\u00A0"}
    </div>
  ))}

  {message.bookingStatus === "awaiting_confirmation" &&
    message.actionId && (
      <button
        type="button"
        className="book-button"
        onClick={() => handleConfirmAIBooking(message.actionId)}
        disabled={chatLoading}
        style={{ marginTop: "12px" }}
      >
        {chatLoading ? "Processing..." : "Confirm Booking"}
      </button>
    )}

{message.reschedulingStatus === "awaiting_confirmation" &&
  message.actionId && (
    <button
      type="button"
      className="book-button"
      onClick={() =>
        handleConfirmAIAction(message.actionId, "rescheduling")
      }
      disabled={chatLoading}
      style={{ marginTop: "12px" }}
    >
      {chatLoading ? "Processing..." : "Confirm Rescheduling"}
    </button>
  )}

</div>

              {message.sender === "user" && (
                <div className="message-avatar user-avatar">
                  <UserRound size={19} />
                </div>
              )}
            </div>
          ))}
          {chatLoading && (
  <div className="chat-message ai-message">
    <div className="message-avatar">
      <Bot size={19} />
    </div>

    <div className="message-bubble">
      Thinking...
    </div>
  </div>
)}
        </div>
        {/* Patient Identification Form */}
{requiresPatientIdentification && (
  <div className="booking-panel">
    <h3>Patient Identification</h3>

    <p>
      Please verify your registered patient details before
      using AI appointment booking.
    </p>

    <form onSubmit={handleIdentifyPatient}>
      <div className="form-group">
        <label htmlFor="ai-patient-id">
          Patient ID
        </label>

        <input
          type="number"
          id="ai-patient-id"
          min="1"
          value={identificationForm.patient_id}
          onChange={(event) =>
            setIdentificationForm((previous) => ({
              ...previous,
              patient_id: event.target.value
            }))
          }
          placeholder="Enter your patient ID"
          required
        />
      </div>

      <div className="form-group">
        <label htmlFor="ai-patient-email">
          Registered Email
        </label>

        <input
          type="email"
          id="ai-patient-email"
          value={identificationForm.email}
          onChange={(event) =>
            setIdentificationForm((previous) => ({
              ...previous,
              email: event.target.value
            }))
          }
          placeholder="Enter your registered email"
          required
        />
      </div>

      {identificationError && (
        <div className="appointment-alert error-alert">
          {identificationError}
        </div>
      )}

      <button
        type="submit"
        className="book-button"
        disabled={identificationLoading}
      >
        {identificationLoading
          ? "Verifying..."
          : "Verify Patient"}
      </button>
    </form>
  </div>
)}
        <div className="chat-suggestions">
          <p>Try asking:</p>

          <div className="suggestion-buttons">
            <button
              type="button"
              onClick={() =>
                setChatInput("I want to book an appointment")
              }
            >
              Book appointment
            </button>

            <button
              type="button"
              onClick={() =>
                setChatInput("Show available doctors")
              }
            >
              Find doctors
            </button>

            <button
              type="button"
              onClick={() =>
                setChatInput("How can I manage my appointments?")
              }
            >
              Manage appointments
            </button>
          </div>
        </div>

        <form
          className="chat-input-area"
          onSubmit={handleSendMessage}
        >
          <input
            type="text"
            placeholder="Type your message here..."
            value={chatInput}
            onChange={(event) => setChatInput(event.target.value)}
          />

          <button
            type="submit"
            disabled={!chatInput.trim() || chatLoading}
            aria-label="Send message"
          >
            {chatLoading ? (
              <span>...</span>
            ) : (
              <Send size={19} />
            )}
          </button>
        </form>

        <p className="chat-disclaimer">
          HealthAssist AI provides general healthcare service assistance.
          It does not replace professional medical advice or emergency care.
        </p>
      </div>
    </div>
  );

  // Dashboard page
  const renderDashboard = () => (
    <>
      <div className="welcome-section">
        <div>
          <h1>Healthcare made simpler.</h1>
          <p>
            Manage appointments and get healthcare service assistance
            with AI.
          </p>
        </div>

        <div className="welcome-icon">
          <HeartPulse size={65} />
        </div>
      </div>

      <h2 className="section-title">Overview</h2>

      <div className="stats-grid">
        <div className="stat-card">
          <div className="stat-icon blue">
            <CalendarDays />
          </div>
          <p>Total Appointments</p>
          <h2>{loading ? "..." : error ? "--" : appointments.length}</h2>
          <span>
            {loading ? "Loading..." : error || "Live data from database"}
          </span>
        </div>

        <div className="stat-card">
          <div className="stat-icon green">
            <Users />
          </div>
          <p>Total Patients</p>
          <h2>{loading ? "..." : error ? "--" : patients.length}</h2>
          <span>
            {loading ? "Loading..." : error || "Live data from database"}
          </span>
        </div>

        <div className="stat-card">
          <div className="stat-icon purple">
            <Stethoscope />
          </div>
          <p>Total Doctors</p>
          <h2>{loading ? "..." : error ? "--" : doctors.length}</h2>
          <span>
            {loading ? "Loading..." : error || "Live data from database"}
          </span>
        </div>

        <div className="stat-card">
          <div className="stat-icon orange">
            <Clock />
          </div>
          <p>Pending Requests</p>
          <h2>{loading ? "..." : error ? "--" : pendingRequests}</h2>
          <span>
            {loading ? "Loading..." : error || "Live data from database"}
          </span>
        </div>
      </div>

      <div className="bottom-grid">
        <div className="panel">
          <h2>Quick Actions</h2>

          <button
            className="action-button"
            onClick={() => navigateTo("Appointments")}
          >
            <CalendarDays />
            Book an Appointment
            <ArrowRight />
          </button>

          <button
            className="action-button"
            onClick={() => navigateTo("Doctors")}
          >
            <Stethoscope />
            Find a Doctor
            <ArrowRight />
          </button>

          <button
            className="action-button"
            onClick={() => navigateTo("AI Assistant")}
          >
            <MessageCircle />
            Ask AI Assistant
            <ArrowRight />
          </button>
        </div>

        <div className="panel assistance-panel">
          <div className="assistant-icon">
            <MessageCircle size={32} />
          </div>

          <h2>Need assistance?</h2>

          <p>
            Our AI assistant can help you with hospital services,
            appointment information and general queries.
          </p>

          <button
            className="chat-button"
            onClick={() => navigateTo("AI Assistant")}
          >
            Start Conversation <ArrowRight size={17} />
          </button>
        </div>
      </div>
    </>
  );

  return (
    <div className="app-container">

      {/* Sidebar */}
      <aside className={`sidebar ${menuOpen ? "open" : ""}`}>
        <div className="brand">
          <HeartPulse size={30} />
          <h2>HealthAssist AI</h2>
          <button
            className="close-menu"
            onClick={() => setMenuOpen(false)}
          >
            <X />
          </button>
        </div>

        <p className="menu-heading">MAIN MENU</p>

        <nav>
          {menuItems.map((item) => {
            const Icon = item.icon;

            return (
              <button
                key={item.name}
                className={`nav-item ${
                  activePage === item.name ? "active" : ""
                }`}
                onClick={() => navigateTo(item.name)}
              >
                <Icon size={19} />
                <span>{item.name}</span>
              </button>
            );
          })}
        </nav>

        <div className="sidebar-bottom">
          <HeartPulse size={24} />
          <p>Your healthcare assistance platform</p>
        </div>
      </aside>

      {/* Main Content */}
      <main className="main-content">

        <header className="topbar">
          <button
            className="menu-toggle"
            onClick={() => setMenuOpen(!menuOpen)}
          >
            <Menu />
          </button>

          <div>
            <h3>{activePage}</h3>
            <p>Welcome to HealthAssist AI</p>
          </div>

          <div className="profile">
            <UserRound size={22} />
            <span>Admin</span>
          </div>
        </header>

        <section className="content-area">
          {activePage === "Dashboard" && renderDashboard()}
          {activePage === "Patients" && renderPatientsPage()}
          {activePage === "Doctors" && renderDoctorsPage()}
          {activePage === "Appointments" && renderAppointmentsPage()}
          {activePage === "Healthcare Services" && renderHealthcareServicesPage()}
          {activePage === "Staff Escalation" && renderStaffEscalationPage()}
          {activePage === "AI Assistant" && renderAIAssistant()}

          <footer>
            HealthAssist AI © 2026 | Healthcare Service Assistance Platform
          </footer>
        </section>
      </main>
    </div>
  );
}

export default App;
