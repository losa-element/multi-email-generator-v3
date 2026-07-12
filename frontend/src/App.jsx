import { useState } from "react";
import axios from "axios";
import {
  Upload,
  Send,
  FileText,
  Trash2,
  CheckCircle,
  AlertTriangle,
} from "lucide-react";
import "./App.css";

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL;

export default function App() {
  const [file, setFile] = useState(null);
  const [job, setJob] = useState(null);
  const [jobs, setJobs] = useState([]);
  const [composeData, setComposeData] = useState({
    subject: "Safe Bulk Test",
    body_template:
      "Hello {name},\n\nThis is a safe backend bulk test for {email}.\n\nRegards,\nSai",
    links: [{ label: "Google Form", url: "https://forms.google.com" }],
  });

  const [senderEmail, setSenderEmail] = useState("");
  const [testRecipientEmail, setTestRecipientEmail] = useState("");
  const [message, setMessage] = useState("");

  const showMessage = (text) => {
    setMessage(text);
    setTimeout(() => setMessage(""), 5000);
  };

  const uploadCsv = async () => {
    try {
      if (!file) {
        showMessage("Please choose a CSV file first.");
        return;
      }

      const formData = new FormData();
      formData.append("file", file);

      const response = await axios.post(
        `${API_BASE_URL}/api/jobs/upload-csv`,
        formData
      );

      setJob(response.data);
      showMessage("CSV uploaded and validated successfully.");
    } catch (error) {
      showMessage(error.response?.data?.detail || "CSV upload failed.");
    }
  };

  const composeEmail = async () => {
    try {
      if (!job?.job_id) {
        showMessage("Upload CSV first.");
        return;
      }

      const response = await axios.post(
        `${API_BASE_URL}/api/jobs/${job.job_id}/compose`,
        composeData
      );

      setJob((prev) => ({ ...prev, ...response.data }));
      showMessage("Email composed successfully.");
    } catch (error) {
      showMessage(error.response?.data?.detail || "Compose failed.");
    }
  };

  const sendTest = async () => {
    try {
      if (!job?.job_id) {
        showMessage("Upload and compose first.");
        return;
      }

      if (!senderEmail || !testRecipientEmail) {
        showMessage("Enter sender and test recipient email.");
        return;
      }

      const response = await axios.post(
        `${API_BASE_URL}/api/jobs/${job.job_id}/send-test`,
        {
          sender_email: senderEmail,
          test_recipient_email: testRecipientEmail,
        }
      );

      setJob((prev) => ({ ...prev, test_sent: true, ...response.data }));
      showMessage("Test email sent successfully.");
    } catch (error) {
      showMessage(error.response?.data?.detail || "Test email failed.");
    }
  };

  const sendBulk = async () => {
    try {
      if (!job?.job_id) {
        showMessage("Upload, compose, and test first.");
        return;
      }

      const confirmed = window.confirm(
        "Final confirmation: send bulk email to all valid contacts?"
      );

      if (!confirmed) return;

      const response = await axios.post(
        `${API_BASE_URL}/api/jobs/${job.job_id}/send-bulk`,
        {
          sender_email: senderEmail,
          confirm_send: true,
        }
      );

      setJob((prev) => ({ ...prev, ...response.data }));
      showMessage("Bulk send completed.");
    } catch (error) {
      showMessage(error.response?.data?.detail || "Bulk send failed.");
    }
  };

  const downloadReport = () => {
    if (!job?.job_id) {
      showMessage("No job selected.");
      return;
    }

    window.open(`${API_BASE_URL}/api/jobs/${job.job_id}/report.csv`, "_blank");
  };

  const loadJobs = async () => {
    try {
      const response = await axios.get(`${API_BASE_URL}/api/jobs`);
      setJobs(response.data.jobs || []);
    } catch {
      showMessage("Could not load jobs.");
    }
  };

  const deleteJob = async (jobId) => {
    try {
      await axios.delete(`${API_BASE_URL}/api/jobs/${jobId}`);
      showMessage("Job deleted.");
      loadJobs();
    } catch {
      showMessage("Could not delete job.");
    }
  };

  return (
    <main className="app-shell">
      <section className="hero">
        <div>
          <p className="eyebrow">Multi Email Generator V3</p>
          <h1>Professional Gmail OAuth Bulk Email Dashboard</h1>
          <p className="hero-text">
            Upload CSV, validate contacts, compose personalized emails, send a
            test email, run confirmed bulk sending, and download reports.
          </p>
        </div>

        <div className="status-card">
          <CheckCircle size={28} />
          <div>
            <strong>Backend API</strong>
            <span>{API_BASE_URL}</span>
          </div>
        </div>
      </section>

      {message && <div className="message">{message}</div>}

      <section className="grid">
        <div className="panel">
          <h2>
            <Upload size={20} /> 1. Upload CSV
          </h2>

          <input
            type="file"
            accept=".csv"
            onChange={(event) => setFile(event.target.files[0])}
          />

          <button onClick={uploadCsv}>Upload & Validate</button>

          {job && (
            <div className="summary">
              <p>
                <strong>Job ID:</strong> {job.job_id}
              </p>
              <p>
                <strong>Valid:</strong> {job.valid_count}
              </p>
              <p>
                <strong>Invalid:</strong> {job.invalid_count}
              </p>
              <p>
                <strong>Duplicate:</strong> {job.duplicate_count}
              </p>
            </div>
          )}
        </div>

        <div className="panel">
          <h2>
            <FileText size={20} /> 2. Compose Email
          </h2>

          <label>Subject</label>
          <input
            value={composeData.subject}
            onChange={(e) =>
              setComposeData({ ...composeData, subject: e.target.value })
            }
          />

          <label>Body Template</label>
          <textarea
            rows="8"
            value={composeData.body_template}
            onChange={(e) =>
              setComposeData({ ...composeData, body_template: e.target.value })
            }
          />

          <p className="hint">
            Supported variables: {"{name}"}, {"{email}"}, {"{phone}"}
          </p>

          <button onClick={composeEmail}>Save Compose</button>

          {job?.first_email_preview && (
            <pre className="preview">{job.first_email_preview}</pre>
          )}
        </div>

        <div className="panel">
          <h2>
            <Send size={20} /> 3. Test & Bulk Send
          </h2>

          <label>Sender Gmail</label>
          <input
            placeholder="yourgmail@gmail.com"
            value={senderEmail}
            onChange={(e) => setSenderEmail(e.target.value)}
          />

          <label>Test Recipient Gmail</label>
          <input
            placeholder="yourgmail@gmail.com"
            value={testRecipientEmail}
            onChange={(e) => setTestRecipientEmail(e.target.value)}
          />

          <button onClick={sendTest}>Send Test Email</button>
          <button className="danger" onClick={sendBulk}>
            Final Bulk Send
          </button>
          <button onClick={downloadReport}>Download Report CSV</button>

          <div className="summary">
            <p>
              <strong>Status:</strong> {job?.status || "No job yet"}
            </p>
            <p>
              <strong>Sent:</strong> {job?.sent_count ?? "-"}
            </p>
            <p>
              <strong>Failed:</strong> {job?.failed_count ?? "-"}
            </p>
            <p>
              <strong>Skipped:</strong> {job?.skipped_count ?? "-"}
            </p>
          </div>
        </div>

        <div className="panel">
          <h2>
            <AlertTriangle size={20} /> 4. Job History
          </h2>

          <button onClick={loadJobs}>Refresh Jobs</button>

          <div className="job-list">
            {jobs.map((item) => (
              <div className="job-row" key={item.job_id}>
                <div>
                  <strong>{item.filename}</strong>
                  <span>
                    {item.status} • valid {item.valid_count}
                  </span>
                  <small>{item.job_id}</small>
                </div>

                <button
                  className="icon-btn"
                  onClick={() => deleteJob(item.job_id)}
                >
                  <Trash2 size={16} />
                </button>
              </div>
            ))}
          </div>
        </div>
      </section>
    </main>
  );
}