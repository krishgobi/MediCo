// Main hello button functionality
document.getElementById("helloBtn").addEventListener("click", async () => {
  const res = await fetch("/api/hello");
  const data = await res.json();
  document.getElementById("response").innerText = data.message;
});

// Admin functionality
const adminBtn = document.getElementById("adminBtn");
const adminModal = document.getElementById("adminModal");
const closeModal = document.querySelector(".close");
const adminForm = document.getElementById("adminForm");
const loginMessage = document.getElementById("loginMessage");

// Admin credentials
const ADMIN_USERNAME = "Gobi";
const ADMIN_PASSWORD = "Gobi@14";

// Open admin modal
adminBtn.addEventListener("click", () => {
  adminModal.style.display = "block";
  document.getElementById("adminUsername").focus();
});

// Close modal when clicking X
closeModal.addEventListener("click", () => {
  adminModal.style.display = "none";
  clearForm();
});

// Close modal when clicking outside
window.addEventListener("click", (event) => {
  if (event.target === adminModal) {
    adminModal.style.display = "none";
    clearForm();
  }
});

// Handle admin login form submission
adminForm.addEventListener("submit", (e) => {
  e.preventDefault();
  
  const username = document.getElementById("adminUsername").value;
  const password = document.getElementById("adminPassword").value;
  
  if (username === ADMIN_USERNAME && password === ADMIN_PASSWORD) {
    showMessage("Login successful! Welcome, Admin.", "success");
    setTimeout(() => {
      adminModal.style.display = "none";
      clearForm();
      // Here you can redirect to admin panel or show admin features
      showAdminPanel();
    }, 1500);
  } else {
    showMessage("Invalid username or password. Please try again.", "error");
    // Clear password field
    document.getElementById("adminPassword").value = "";
  }
});

// Show message in modal
function showMessage(text, type) {
  loginMessage.textContent = text;
  loginMessage.className = `message ${type}`;
  loginMessage.style.display = "block";
}

// Clear form and message
function clearForm() {
  adminForm.reset();
  loginMessage.style.display = "none";
  loginMessage.className = "message";
}

// Show admin panel (placeholder function)
function showAdminPanel() {
  alert("Welcome to Admin Panel!\n\nAdmin features would be implemented here:\n- User management\n- System settings\n- Reports and analytics\n- Content management");
  
  // Change admin button to show logged in status
  adminBtn.innerHTML = "🔓 Admin Panel";
  adminBtn.style.background = "linear-gradient(135deg, #4caf50, #45a049)";
  
  // Reset after 5 seconds for demo purposes
  setTimeout(() => {
    adminBtn.innerHTML = "🔐 Admin";
    adminBtn.style.background = "linear-gradient(135deg, #ff6b6b, #ee5a52)";
  }, 5000);
}

// Add keyboard shortcuts
document.addEventListener("keydown", (e) => {
  // ESC to close modal
  if (e.key === "Escape" && adminModal.style.display === "block") {
    adminModal.style.display = "none";
    clearForm();
  }
  
  // Ctrl+Alt+A to open admin panel quickly
  if (e.ctrlKey && e.altKey && e.key === "a") {
    e.preventDefault();
    adminBtn.click();
  }
});
