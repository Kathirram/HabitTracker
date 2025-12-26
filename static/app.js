let currentDate = null; 
let dailyChart = null;
let allHabitsCache = []; 

function formatWeekLabel(startIso, endIso) {
  const a = new Date(startIso), b = new Date(endIso);
  return a.toLocaleDateString() + " - " + b.toLocaleDateString();
}


function renderTable(data, searchText = "") {
  const days = data.days;
  let habits = data.habits;

  if (searchText) {
    habits = habits.filter(h =>
      h.name.toLowerCase().includes(searchText.toLowerCase())
    );
  }

  let html = "<thead class='table-light'><tr><th>Habit</th>";
  days.forEach(d => {
    const dt = new Date(d + "T00:00:00");
    html += `<th class="text-center">${dt.toLocaleDateString(undefined, { weekday: 'short' })}<br>
             <small>${dt.toLocaleDateString()}</small></th>`;
  });
  html += "<th class='text-center'>Weekly<br>Total</th></tr></thead><tbody>";

  if (habits.length === 0) {
    html += `<tr><td colspan="${days.length + 2}" class="text-center text-muted py-4">
              No habits found
            </td></tr>`;
  } else {
    habits.forEach(h => {
      html += `<tr data-habit-id="${h.id}">
        <td class="align-middle">${h.name}</td>`;
      days.forEach(d => {
        const val = h.entries[d] || 0;
        html += `<td class="text-center cell ${val ? 'table-success' : ''}"
                   data-date="${d}" data-habit="${h.id}">
                   <button class="btn btn-sm btn-outline-secondary">
                     ${val ? '✓' : ''}
                   </button>
                 </td>`;
      });
      html += `<td class="text-center align-middle">
                <div class="h5 mb-0">${h.weekly_total}</div>
                <div class="small text-muted">${Math.round((h.weekly_total / 7) * 100)}%</div>
               </td></tr>`;
    });
  }

  html += "</tbody>";
  $("#habitTable").html(html);


  $(".cell").off("click").on("click", function () {
    const date = $(this).data("date");
    const habit = $(this).data("habit");
    const isOn = $(this).hasClass("table-success");
    const value = isOn ? 0 : 1;

    $.ajax({
      url: "/api/entry",
      method: "POST",
      contentType: "application/json",
      data: JSON.stringify({ habit_id: habit, date: date, value: value })
    }).done(() => loadWeek(currentDate));
  });
}

function loadWeek(baseDate) {
  const dateStr = baseDate ? baseDate.toISOString().slice(0, 10) : "";
  const url = "/api/week" + (dateStr ? "?date=" + dateStr : "");

  $.getJSON(url, function (data) {
    currentDate = new Date(data.start + "T00:00:00");
    $("#weekLabel").text(formatWeekLabel(data.start, data.end));
    allHabitsCache = data;
    renderTable(data, $("#searchHabitInput").val());
    renderChart(data.days, data.daily_sums);
  });
}


function renderChart(days, sums) {
  const labels = days.map(d =>
    new Date(d + "T00:00:00").toLocaleDateString(undefined, { weekday: 'short' })
  );

  const ctx = document.getElementById("dailyChart").getContext("2d");
  if (dailyChart) dailyChart.destroy();

  dailyChart = new Chart(ctx, {
    type: "line",
    data: {
      labels: labels,
      datasets: [{
        data: sums,
        borderWidth: 2,
        tension: 0.3,
        pointRadius: 5
      }]
    },
    options: {
      scales: { y: { beginAtZero: true } },
      plugins: { legend: { display: false } }
    }
  });
}


$(function () {

  loadWeek(null);

  
  $("#addHabitBtn").on("click", function () {
    const name = $("#newHabitInput").val().trim();
    if (!name) return alert("Enter habit name");

    $.ajax({
      url: "/api/habit",
      method: "POST",
      contentType: "application/json",
      data: JSON.stringify({ name })
    }).done(() => {
      $("#newHabitInput").val("");
      loadWeek(currentDate);
    });
  });


  $("#prevWeek").on("click", function () {
    currentDate.setDate(currentDate.getDate() - 7);
    loadWeek(currentDate);
  });

  $("#nextWeek").on("click", function () {
    currentDate.setDate(currentDate.getDate() + 7);
    loadWeek(currentDate);
  });

  $("#searchHabitInput").on("input", function () {
    renderTable(allHabitsCache, $(this).val());
  });
});
