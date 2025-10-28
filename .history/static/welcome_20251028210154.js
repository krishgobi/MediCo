// Welcome Page JavaScript

// Check if user is authenticated
const userData = JSON.parse(sessionStorage.getItem('userData') || '{}');
if (!userData.username) {
    window.location.href = '/';
}

// DOM Elements
const welcomeTitle = document.getElementById('welcomeTitle');
const personalizedSubtitle = document.getElementById('personalizedSubtitle');
const pageTitle = document.getElementById('pageTitle');
const navBrand = document.getElementById('navBrand');
const logoutUserBtn = document.getElementById('logoutUserBtn');

// Initialize the page
document.addEventListener('DOMContentLoaded', function() {
    initializePersonalization();
    setupEventListeners();
});

// Personalize the page content
function initializePersonalization() {
    const username = userData.username || 'User';
    
    // Update page title and headers
    pageTitle.textContent = `${username}'s Medico Portal`;
    welcomeTitle.textContent = `Welcome back, ${username}! 👋`;
    personalizedSubtitle.textContent = `${username}'s Medico Portal - Your personalized dashboard`;
    navBrand.textContent = `🎓 ${username}'s Medico`;
    
    // Update email display
    const userEmailSpan = document.getElementById('userEmail');
    if (userEmailSpan) {
        userEmailSpan.textContent = userData.email || 'Not provided';
        
        // Add visual indicator for email status
        if (userData.email) {
            userEmailSpan.style.color = '#2e7d32';
            userEmailSpan.style.fontWeight = '600';
        } else {
            userEmailSpan.style.color = '#d32f2f';
            userEmailSpan.style.fontStyle = 'italic';
        }
    }
    
    // Update dynamic background based on username
    updatePersonalizedBackground(username);
    
    console.log('Page personalized for:', userData);
}

// Update personalized background
function updatePersonalizedBackground(username) {
    // Create a simple hash from username to generate consistent colors
    let hash = 0;
    for (let i = 0; i < username.length; i++) {
        hash = username.charCodeAt(i) + ((hash << 5) - hash);
    }
    
    // Generate colors based on hash
    const hue1 = Math.abs(hash % 360);
    const hue2 = (hue1 + 60) % 360;
    
    // Apply personalized gradient
    document.body.style.background = `linear-gradient(135deg, hsl(${hue1}, 70%, 60%) 0%, hsl(${hue2}, 70%, 60%) 100%)`;
}

// Setup event listeners
function setupEventListeners() {
  // Logout functionality
  if (logoutUserBtn) logoutUserBtn.addEventListener('click', logout);

  // Modal and button elements (grab inside setup to ensure DOM is ready)
  const subjectsModalEl = document.getElementById('subjectsModal');
  const historyModalEl = document.getElementById('historyModal');
  const viewHistoryModalEl = document.getElementById('viewHistoryModal');
  const subjectsBtnEl = document.getElementById('subjectsBtn');
  const addHistoryBtnEl = document.getElementById('addHistoryBtn');
  const viewHistoryBtnEl = document.getElementById('viewHistoryBtn');

  // Open Subjects modal
  if (subjectsBtnEl) {
    subjectsBtnEl.addEventListener('click', (ev) => {
      ev.preventDefault();
      if (subjectsModalEl) {
        subjectsModalEl.style.display = 'block';
        console.log('subjectsBtn clicked - opening modal');
        loadSubjects();
      } else {
        console.error('subjectsModal element not found');
      }
    });
  }

  // Open History modal
  if (addHistoryBtnEl) {
    addHistoryBtnEl.addEventListener('click', (ev) => {
      ev.preventDefault();
      if (historyModalEl) {
        historyModalEl.style.display = 'block';
        console.log('addHistoryBtn clicked - opening history modal');
        loadSubjectsForDropdown();
      } else {
        console.error('historyModal element not found');
      }
    });
  }

  // Open View History modal
  if (viewHistoryBtnEl) {
    viewHistoryBtnEl.addEventListener('click', (ev) => {
      ev.preventDefault();
      if (viewHistoryModalEl) {
        viewHistoryModalEl.style.display = 'block';
        console.log('viewHistoryBtn clicked - opening view history modal');
        loadUserMedicalHistory();
      } else {
        console.error('viewHistoryModal element not found');
      }
    });
  }

  // Close modal buttons
  document.querySelectorAll('.close').forEach(closeBtn => {
    closeBtn.addEventListener('click', (e) => {
      const m = e.target.closest('.modal');
      if (m) m.style.display = 'none';
    });
  });

  // Close modal when clicking outside
  window.addEventListener('click', (e) => {
    if (e.target.classList && e.target.classList.contains('modal')) {
      e.target.style.display = 'none';
    }
  });

  // Wire up subject form if present
  const subjectFormEl = document.getElementById('subjectForm');
  if (subjectFormEl) {
    subjectFormEl.addEventListener('submit', async (e) => {
      e.preventDefault();
      const formData = new FormData(e.target);
      const subjectData = {
        name: formData.get('subjectName'),
        staff: formData.get('staffName')
      };

      try {
        const response = await fetch('/api/subjects', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(subjectData)
        });

        if (response.ok) {
          showFormMessage('subjectMessage', 'Subject added successfully!', 'success');
          e.target.reset();
          loadSubjects();
        } else {
          const txt = await response.text();
          throw new Error(`Failed to add subject (${response.status}): ${txt}`);
        }
      } catch (err) {
        console.error('Error adding subject (setup):', err);
        showFormMessage('subjectMessage', `Error adding subject: ${err.message}`, 'error');
      }
    });
  }
  
  // Wire up history form (id in HTML is 'addHistoryForm')
  const historyFormEl = document.getElementById('addHistoryForm');
  if (historyFormEl) {
    historyFormEl.addEventListener('submit', async (e) => {
      e.preventDefault();
      const formData = new FormData(e.target);
      formData.append('created_by', userData.username);

      try {
        const response = await fetch('/api/medical-history', {
          method: 'POST',
          body: formData
        });

        if (response.ok) {
          showFormMessage('historyMessage', 'Medical history added successfully!', 'success');
          e.target.reset();
        } else {
          const txt = await response.text();
          throw new Error(`Failed to add medical history (${response.status}): ${txt}`);
        }
      } catch (err) {
        console.error('Error adding medical history (setup):', err);
        showFormMessage('historyMessage', `Error adding history: ${err.message}`, 'error');
      }
    });
  }

  // Email editing functionality
  const editEmailBtn = document.getElementById('editEmailBtn');
  const emailEditForm = document.getElementById('emailEditForm');
  const saveEmailBtn = document.getElementById('saveEmailBtn');
  const cancelEmailBtn = document.getElementById('cancelEmailBtn');
  const newEmailInput = document.getElementById('newEmailInput');
  const testEmailBtn = document.getElementById('testEmailBtn');

  if (editEmailBtn) {
    editEmailBtn.addEventListener('click', () => {
      emailEditForm.style.display = 'block';
      newEmailInput.value = userData.email || '';
      newEmailInput.focus();
    });
  }

  if (cancelEmailBtn) {
    cancelEmailBtn.addEventListener('click', () => {
      emailEditForm.style.display = 'none';
      newEmailInput.value = '';
    });
  }

  if (testEmailBtn) {
    testEmailBtn.addEventListener('click', async () => {
      if (!userData.email) {
        showFormMessage('emailMessage', 'Please add an email address first before testing.', 'error');
        return;
      }
      
      // Show loading state
      testEmailBtn.disabled = true;
      testEmailBtn.textContent = '📤 Sending...';
      
      try {
        const response = await fetch(`/api/test-email/${userData.username}`, {
          method: 'POST'
        });
        
        if (response.ok) {
          const result = await response.json();
          showFormMessage('emailMessage', `Test email sent successfully to ${result.email}! Check your inbox.`, 'success');
        } else {
          const errorText = await response.text();
          throw new Error(`Server error (${response.status}): ${errorText}`);
        }
      } catch (err) {
        console.error('Error sending test email:', err);
        showFormMessage('emailMessage', `Error sending test email: ${err.message}`, 'error');
      } finally {
        // Restore button state
        testEmailBtn.disabled = false;
        testEmailBtn.textContent = '🧪 Test Email';
      }
    });
  }

  if (saveEmailBtn) {
    saveEmailBtn.addEventListener('click', async () => {
      const newEmail = newEmailInput.value.trim();
      
      console.log('Attempting to save email:', newEmail);
      console.log('Current userData:', userData);
      
      // Check if user ID exists
      if (!userData.id) {
        console.error('User ID not found in userData');
        showFormMessage('emailMessage', 'User session error. Please login again.', 'error');
        return;
      }
      
      // Basic email validation
      if (newEmail && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(newEmail)) {
        showFormMessage('emailMessage', 'Please enter a valid email address.', 'error');
        return;
      }

      try {
        console.log(`Making PUT request to /api/users/${userData.id}`);
        const response = await fetch(`/api/users/${userData.id}`, {
          method: 'PUT',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ email: newEmail || null })
        });

        console.log('Response status:', response.status);
        
        if (response.ok) {
          const updatedUser = await response.json();
          console.log('Updated user:', updatedUser);
          
          userData.email = updatedUser.email;
          sessionStorage.setItem('userData', JSON.stringify(userData));
          
          document.getElementById('userEmail').textContent = userData.email || 'Not provided';
          emailEditForm.style.display = 'none';
          showFormMessage('emailMessage', 'Email updated successfully!', 'success');
        } else {
          const errorText = await response.text();
          console.error('Server error:', response.status, errorText);
          throw new Error(`Server error (${response.status}): ${errorText}`);
        }
      } catch (err) {
        console.error('Error updating email:', err);
        showFormMessage('emailMessage', `Error updating email: ${err.message}`, 'error');
      }
    });
  }
}

// Logout function
function logout() {
    // Clear session data
    sessionStorage.removeItem('userData');
    
    // Show logout message
    showMessage('Logging out... See you soon! 👋', 'success');
    
    // Redirect after delay
    setTimeout(() => {
        window.location.href = '/';
    }, 1500);
}

// Utility functions
function showMessage(message, type) {
    // Create a temporary message element
    const messageEl = document.createElement('div');
    messageEl.className = `message-toast ${type}`;
    messageEl.textContent = message;
    messageEl.style.cssText = `
        position: fixed;
        top: 20px;
        right: 20px;
        background: rgba(255, 255, 255, 0.95);
        backdrop-filter: blur(10px);
        padding: 15px 25px;
        border-radius: 15px;
        box-shadow: 0 10px 25px rgba(0, 0, 0, 0.1);
        border: 1px solid rgba(255, 255, 255, 0.2);
        z-index: 3000;
        font-weight: 600;
        animation: slideInRight 0.3s ease;
        color: ${type === 'success' ? '#2e7d32' : '#c62828'};
    `;
    
    document.body.appendChild(messageEl);
    
    // Auto remove after 3 seconds
    setTimeout(() => {
        messageEl.style.animation = 'slideOutRight 0.3s ease';
        setTimeout(() => {
            if (document.body.contains(messageEl)) {
                document.body.removeChild(messageEl);
            }
        }, 300);
    }, 3000);
}

// Add animation styles
const style = document.createElement('style');
style.textContent = `
    @keyframes slideInRight {
        from { transform: translateX(100%); opacity: 0; }
        to { transform: translateX(0); opacity: 1; }
    }
    
    @keyframes slideOutRight {
        from { transform: translateX(0); opacity: 1; }
        to { transform: translateX(100%); opacity: 0; }
    }
`;
document.head.appendChild(style);

// Log successful initialization
console.log('Welcome page initialized for user:', userData.username);

// (modal management is wired inside setupEventListeners)

// =====================================================
// 🔹 Subjects Management
// =====================================================

// Load and display subjects
async function loadSubjects() {
  try {
    console.log('Loading subjects...');
    const response = await fetch('/api/subjects');
    
    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`);
    }
    
    const subjects = await response.json();
    console.log('Subjects loaded:', subjects);
    
    const subjectsGrid = document.getElementById('subjectsGrid');
    if (!subjectsGrid) {
      console.error('subjectsGrid element not found');
      return;
    }
    
    if (subjects.length === 0) {
      subjectsGrid.innerHTML = `
        <div class="no-subjects">
          <p>📚 No subjects added yet</p>
          <span>Add your first subject using the form above!</span>
        </div>
      `;
    } else {
      subjectsGrid.innerHTML = subjects.map(subject => `
        <div class="subject-card">
          <h4>${subject.name}</h4>
          <p><strong>Staff:</strong> ${subject.staff}</p>
          <p><small>Added: ${new Date(subject.created_at).toLocaleDateString()}</small></p>
          <div class="subject-actions">
            <button class="delete-subject-btn" onclick="deleteSubject(${subject.id})">
              🗑️ Delete
            </button>
          </div>
        </div>
      `).join('');
    }
  } catch (error) {
    console.error('Error loading subjects:', error);
    const subjectsGrid = document.getElementById('subjectsGrid');
    if (subjectsGrid) {
      subjectsGrid.innerHTML = `
        <div class="no-subjects">
          <p>❌ Error loading subjects</p>
          <span>Please try again or contact support</span>
        </div>
      `;
    }
    showFormMessage('subjectMessage', `Error loading subjects: ${error.message}`, 'error');
  }
}

// (subject form handling is attached inside setupEventListeners)

// Delete subject
async function deleteSubject(subjectId) {
  if (!confirm('Are you sure you want to delete this subject?')) return;
  
  try {
    const response = await fetch(`/api/subjects/${subjectId}`, {
      method: 'DELETE'
    });
    
    if (response.ok) {
      showFormMessage('subjectMessage', 'Subject deleted successfully!', 'success');
      loadSubjects();
    } else {
      throw new Error('Failed to delete subject');
    }
  } catch (error) {
    console.error('Error deleting subject:', error);
    showFormMessage('subjectMessage', 'Error deleting subject', 'error');
  }
}

// =====================================================
// 🔹 Medical History Management
// =====================================================

// Load subjects for dropdown
async function loadSubjectsForDropdown() {
  try {
    const response = await fetch('/api/subjects');
    const subjects = await response.json();
    
    const subjectSelect = document.getElementById('historySubject');
    subjectSelect.innerHTML = '<option value="">Select a subject...</option>';
    
    subjects.forEach(subject => {
      const option = document.createElement('option');
      option.value = subject.id;
      option.textContent = subject.name;
      subjectSelect.appendChild(option);
    });
  } catch (error) {
    console.error('Error loading subjects for dropdown:', error);
  }
}

// (medical history form handling is attached inside setupEventListeners)

// =====================================================
// 🔹 Medical History Viewing
// =====================================================

// Load and display user's medical history records
async function loadUserMedicalHistory() {
  try {
    console.log('Loading user medical history...');
    const response = await fetch(`/api/medical-history/user/${userData.username}`);
    
    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`);
    }
    
    const historyRecords = await response.json();
    console.log('Medical history loaded:', historyRecords);
    
    const historyGrid = document.getElementById('historyGrid');
    if (!historyGrid) {
      console.error('historyGrid element not found');
      return;
    }
    
    if (historyRecords.length === 0) {
      historyGrid.innerHTML = `
        <div class="no-history">
          <p>📋 No medical history records yet</p>
          <span>Add your first medical history record using the "Add History" button!</span>
        </div>
      `;
    } else {
      historyGrid.innerHTML = historyRecords.map(record => `
        <div class="history-card">
          <div class="history-header">
            <h4>${record.patient_name}</h4>
            <span class="subject-badge">${record.subject_name}</span>
          </div>
          <div class="history-details">
            ${record.patient_age ? `<p><strong>Age:</strong> ${record.patient_age}</p>` : ''}
            ${record.patient_gender ? `<p><strong>Gender:</strong> ${record.patient_gender}</p>` : ''}
            ${record.condition_description ? `<p><strong>Condition:</strong> ${record.condition_description}</p>` : ''}
            ${record.diagnosis ? `<p><strong>Diagnosis:</strong> ${record.diagnosis}</p>` : ''}
            ${record.treatment ? `<p><strong>Treatment:</strong> ${record.treatment}</p>` : ''}
            ${record.notes ? `<p><strong>Notes:</strong> ${record.notes}</p>` : ''}
            ${record.reminder_datetime ? `<p><strong>Reminder:</strong> ${new Date(record.reminder_datetime).toLocaleString()}</p>` : ''}
            ${record.file_path ? `<p><strong>File:</strong> <a href="${record.file_path}" target="_blank">View Attachment</a></p>` : ''}
          </div>
          <div class="history-meta">
            <small>Created: ${new Date(record.created_at).toLocaleDateString()} ${new Date(record.created_at).toLocaleTimeString()}</small>
          </div>
        </div>
      `).join('');
    }
  } catch (error) {
    console.error('Error loading medical history:', error);
    const historyGrid = document.getElementById('historyGrid');
    if (historyGrid) {
      historyGrid.innerHTML = `
        <div class="no-history">
          <p>❌ Error loading medical history</p>
          <span>Please try again or contact support</span>
        </div>
      `;
    }
    showFormMessage('viewHistoryMessage', `Error loading medical history: ${error.message}`, 'error');
  }
}

// =====================================================
// 🔹 Utility Functions for Forms
// =====================================================

// Show form messages
function showFormMessage(elementId, message, type) {
  const messageElement = document.getElementById(elementId);
  if (!messageElement) {
    console.error(`Message element ${elementId} not found`);
    // Fallback to console
    if (type === 'error') {
      console.error(message);
    } else {
      console.log(message);
    }
    return;
  }
  
  messageElement.textContent = message;
  messageElement.className = `form-message ${type}`;
  messageElement.style.display = 'block';
  
  setTimeout(() => {
    messageElement.style.display = 'none';
  }, 3000);
}