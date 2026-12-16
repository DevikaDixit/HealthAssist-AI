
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
  Trash2
} from "lucide-react";

import { getPatients } from "./services/patientService";
import { getDoctors } from "./services/doctorService";
import {
  getAppointments,
  createAppointment,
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
  const [appointmentMessage, setAppointmentMessage] = useState("");
  const [appointmentError, setAppointmentError] = useState("");

  const [formData, setFormData] = useState({
    patient_id: "",
    doctor_id: "",
    appointment_date: ""
  });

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

  // Placeholder for pages we will build next
  const renderComingSoon = () => (
    <div className="coming-soon-panel">
      <HeartPulse size={45} />
      <h2>{activePage}</h2>
      <p>This section is coming soon. We will build it in the next steps.</p>
    </div>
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

          {activePage === "AI Assistant" && renderComingSoon()}

          <footer>
            HealthAssist AI © 2026 | Healthcare Service Assistance Platform
          </footer>
        </section>
      </main>
    </div>
  );
}

export default App;
