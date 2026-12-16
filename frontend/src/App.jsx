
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

import { getPatients } from "./services/patientService";
import { getDoctors } from "./services/doctorService";
import {
  getAppointments,
  createAppointment,
  updateAppointment,
  deleteAppointment
} from "./services/appointmentService";
import { getStaffRequests } from "./services/staffRequestService";

import "./App.css";

function App() {
  const [activePage, setActivePage] = useState("Dashboard");
  const [menuOpen, setMenuOpen] = useState(false);

  // API data states
  const [patients, setPatients] = useState([]);
  const [doctors, setDoctors] = useState([]);
  const [appointments, setAppointments] = useState([]);
  const [staffRequests, setStaffRequests] = useState([]);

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

  // Fetch dashboard data
  useEffect(() => {
    const fetchDashboardData = async () => {
      try {
        const [
          patientData,
          doctorData,
          appointmentData,
          staffRequestData
        ] = await Promise.all([
          getPatients(),
          getDoctors(),
          getAppointments(),
          getStaffRequests()
        ]);

        setPatients(patientData);
        setDoctors(doctorData);
        setAppointments(appointmentData);
        setStaffRequests(staffRequestData);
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

  const menuItems = [
    { name: "Dashboard", icon: LayoutDashboard },
    { name: "Appointments", icon: CalendarDays },
    { name: "Doctors", icon: Stethoscope },
    { name: "Patients", icon: Users },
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

  // Handle booking form input
  const handleFormChange = (event) => {
    const { name, value } = event.target;

    setFormData((previousData) => ({
      ...previousData,
      [name]: value
    }));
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

  // Convert an appointment date into the value required by datetime-local.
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

  // Open the rescheduling form for a selected appointment.
  const startRescheduling = (appointment) => {
    setAppointmentMessage("");
    setAppointmentError("");
    setReschedulingId(appointment.id);
    setRescheduleDate(toDateTimeLocal(appointment.appointment_date));
  };

  // Save the new appointment date and time.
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

    // Emergency detection must take priority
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

    if (
      emergencyKeywords.some((word) => query.includes(word))
    ) {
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
  const handleSendMessage = (event) => {
    event.preventDefault();

    const message = chatInput.trim();

    if (!message) return;

    const patientMessage = {
      sender: "user",
      text: message
    };

    const assistantMessage = {
      sender: "ai",
      text: generateAssistantReply(message)
    };

    setChatMessages((previousMessages) => [
      ...previousMessages,
      patientMessage,
      assistantMessage
    ]);

    setChatInput("");
  };

  // Patients page
  const renderPatientsPage = () => (
    <div className="management-section">
      <div className="page-heading">
        <div>
          <h2>Patient Management</h2>
          <p>View all registered patients from the database.</p>
        </div>

        <div className="record-count">
          <Users size={18} />
          {loading ? "Loading..." : `${patients.length} Patients`}
        </div>
      </div>

      <div className="table-panel">
        {loading
          ? renderTableMessage("Loading patient records...")
          : error
          ? renderTableMessage(error)
          : patients.length === 0
          ? renderTableMessage("No patients registered yet.")
          : (
            <div className="table-wrapper">
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Patient ID</th>
                    <th>Name</th>
                    <th>Email</th>
                    <th>Phone</th>
                  </tr>
                </thead>

                <tbody>
                  {patients.map((patient) => (
                    <tr key={patient.id}>
                      <td>#{patient.id}</td>
                      <td className="primary-cell">{patient.name}</td>
                      <td>{patient.email}</td>
                      <td>{patient.phone}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
      </div>
    </div>
  );

  // Doctors page
  const renderDoctorsPage = () => (
    <div className="management-section">
      <div className="page-heading">
        <div>
          <h2>Doctor Management</h2>
          <p>View doctors and their current availability.</p>
        </div>

        <div className="record-count">
          <Stethoscope size={18} />
          {loading ? "Loading..." : `${doctors.length} Doctors`}
        </div>
      </div>

      <div className="table-panel">
        {loading
          ? renderTableMessage("Loading doctor records...")
          : error
          ? renderTableMessage(error)
          : doctors.length === 0
          ? renderTableMessage("No doctors registered yet.")
          : (
            <div className="table-wrapper">
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Doctor ID</th>
                    <th>Name</th>
                    <th>Specialization</th>
                    <th>Availability</th>
                  </tr>
                </thead>

                <tbody>
                  {doctors.map((doctor) => (
                    <tr key={doctor.id}>
                      <td>#{doctor.id}</td>
                      <td className="primary-cell">{doctor.name}</td>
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
                    </tr>
                  ))}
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
          <p>View, book and manage patient appointments.</p>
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

      {/* Appointment Table */}
      <div className="table-panel">
        {loading
          ? renderTableMessage("Loading appointment records...")
          : error
          ? renderTableMessage(error)
          : appointments.length === 0
          ? renderTableMessage("No appointments found. Book your first appointment!")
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
                  {appointments.map((appointment) => {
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
              </div>

              {message.sender === "user" && (
                <div className="message-avatar user-avatar">
                  <UserRound size={19} />
                </div>
              )}
            </div>
          ))}
        </div>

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
            disabled={!chatInput.trim()}
            aria-label="Send message"
          >
            <Send size={19} />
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
