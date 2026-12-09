function register() {
const name = document.getElementById('regName').value;
const email = document.getElementById('regEmail').value;
const password = document.getElementById('regPassword').value;
const msg = document.getElementById('registerMsg');


if (!name || !email || !password) {
msg.textContent = 'Please fill all fields';
msg.style.color = 'red';
return;
}


localStorage.setItem('bloonBudsUser', JSON.stringify({ name, email, password }));
window.location.href = 'login.html';
}


function login() {
const email = document.getElementById('loginEmail').value;
const password = document.getElementById('loginPassword').value;
const msg = document.getElementById('loginMsg');


const user = JSON.parse(localStorage.getItem('bloonBudsUser'));


if (!user || user.email !== email || user.password !== password) {
msg.textContent = 'Invalid login details';
msg.style.color = 'red';
} else {
window.location.href = 'home.html';
}
}


function logout() {
window.location.href = 'login.html';
}

// RISK CHART
const ctx = document.getElementById('riskChart');
new Chart(ctx, {
  type: 'line',
  data: {
    labels: ['Week 3','Week 5','Week 8'],
    datasets: [{
      label: 'Risk Level (1=Low, 2=Medium, 3=High)',
      data: [1,1,2],
      borderWidth: 2
    }]
  },
  options: {
    scales: {
      y: {
        ticks: {
          stepSize: 1,
          callback: v => ['','Low','Medium','High'][v]
        },
        min: 1,
        max: 3
      }
    }
  }
});

// PDF GENERATION
function generatePDF() {
  const { jsPDF } = window.jspdf;
  const doc = new jsPDF('l');

  const pageWidth = doc.internal.pageSize.getWidth();
  const pageHeight = doc.internal.pageSize.getHeight();

  /* ---------------- PAGE BORDER ---------------- */
  doc.setDrawColor(200, 120, 160); // soft pink border
  doc.setLineWidth(2);
  doc.rect(10, 10, pageWidth - 20, pageHeight - 20);

  /* ---------------- TITLE ---------------- */
  doc.setFontSize(22);
  doc.setTextColor(214, 51, 132); // pink color
  doc.text(
    'MamaCare Report',
    pageWidth / 2,
    30,
    { align: 'center' }
  );

  /* ---------------- USER DETAILS ---------------- */
  doc.setFontSize(12);
  doc.setTextColor(0, 0, 0);

  doc.text('First Name: ____________________', 20, 50);
  doc.text('Last Name: ____________________', 20, 60);
  doc.text('Email: ________________________', 20, 70);
  doc.text('Age: ____      Week of Pregnancy: ____', 20, 80);

  /* ---------------- TABLE ---------------- */
  doc.autoTable({
    html: '#healthTable',
    startY: 95,
    theme: 'grid',
    headStyles: {
      fillColor: [214, 51, 132], // pink header
      textColor: [255, 255, 255],
      fontSize: 11
    },
    bodyStyles: {
      fontSize: 10
    }
  });

  /* ---------------- SAVE ---------------- */
  doc.save('MamaCare_Weekly_Health_Report.pdf');
}
// Example dynamic risk assignment
function showRisk(level) {
  const card = document.getElementById('riskCard');
  const title = document.getElementById('riskTitle');
  const summary = document.getElementById('riskSummary');

  card.className = 'risk-card ' + level;

  if (level === 'high') {
    title.innerText = 'HIGH RISK';
    summary.innerText = 'Your vitals indicate elevated risk. Immediate medical consultation is advised.';
  } else if (level === 'medium') {
    title.innerText = 'MEDIUM RISK';
    summary.innerText = 'Some vitals need attention. Lifestyle and diet adjustments recommended.';
  }
}