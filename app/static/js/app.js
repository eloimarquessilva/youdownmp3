const form = document.getElementById("download-form");
const urlInput = document.getElementById("url");
const submitButton = document.getElementById("submit-button");
const statusTitle = document.getElementById("status-title");
const statusPill = document.getElementById("status-pill");
const statusMessage = document.getElementById("status-message");
const progressText = document.getElementById("progress-text");
const progressFill = document.getElementById("progress-fill");
const downloadLink = document.getElementById("download-link");
const fileList = document.getElementById("file-list");
const jobIdNode = document.getElementById("job-id");
const emptyState = document.getElementById("empty-state");
const emptyCopy = document.getElementById("empty-copy");
const jobCard = document.getElementById("job-card");
const jobsSummary = document.getElementById("jobs-summary");
const failedCount = document.getElementById("failed-count");
const errorBox = document.getElementById("error-box");
const errorTitle = document.getElementById("error-title");
const errorText = document.getElementById("error-text");
const downloadHelper = document.getElementById("download-helper");
const mascotCaption = document.getElementById("mascot-caption");
const mascotMeterFill = document.getElementById("mascot-meter-fill");
const stageTotalAudio = document.getElementById("stage-total-audio");
const stageLinksProcessed = document.getElementById("stage-links-processed");

let activeJobId = null;
let pollTimer = null;

const STATUS_LABELS = {
  idle: "aguardando",
  queued: "na fila",
  processing: "processando",
  completed: "pronto",
  failed: "falhou",
};

function normalizeState(status) {
  if (status === "queued" || status === "processing") {
    return "processing";
  }

  if (status === "completed" || status === "failed") {
    return status;
  }

  return "idle";
}

function setSubmitLoading(isLoading) {
  submitButton.disabled = isLoading;
  submitButton.classList.toggle("is-loading", isLoading);
}

function formatSummary(job, done, total) {
  const parts = [`${done} / ${total} itens`];
  if (job.failed_items) {
    parts.push(`${job.failed_items} ignorado(s)`);
  }
  return parts.join(" - ");
}

function mascotLine(job, normalizedState) {
  if (normalizedState === "processing") {
    if (job.failed_items) {
      return `"O operador segue no set. ${job.failed_items} item(ns) ficaram pelo caminho."`;
    }
    return '"O operador esta girando os knobs e puxando o audio faixa por faixa."';
  }

  if (normalizedState === "completed") {
    if (job.failed_items) {
      return '"Set entregue com alguns cortes no repertorio, mas o ZIP final esta pronto."';
    }
    return '"Set finalizado. Tudo embalado e pronto para baixar."';
  }

  if (normalizedState === "failed") {
    return '"A sessao travou antes do bis. Tente outro link ou ajuste a URL."';
  }

  return '"Aguardando novo job..."';
}

function meterWidth(normalizedState, percent) {
  if (normalizedState === "processing") {
    return Math.max(24, percent);
  }

  if (normalizedState === "completed") {
    return 100;
  }

  if (normalizedState === "failed") {
    return 34;
  }

  return 12;
}

function updateStageReadouts(job) {
  const total = job.total_items || 0;
  const done = job.processed_items || 0;
  const fileCount = (job.files || []).length;
  const estimatedMb = fileCount > 0 ? (fileCount * 8.2) : 0;

  stageTotalAudio.textContent = `${estimatedMb.toFixed(1)} MB`;
  stageLinksProcessed.textContent = total > 0 ? `${done} / ${total}` : "0 itens";
}

function renderFiles(job, normalizedState) {
  fileList.innerHTML = "";

  const files = job.files || [];
  const totalFiles = files.length || 1;

  files.forEach((name, index) => {
    const item = document.createElement("li");

    const thumb = document.createElement("span");
    thumb.className = "file-thumb";
    thumb.setAttribute("aria-hidden", "true");
    thumb.textContent = "A";

    const track = document.createElement("div");
    track.className = "file-track";

    const head = document.createElement("div");
    head.className = "file-track-head";

    const label = document.createElement("span");
    label.className = "file-name";
    label.textContent = name;

    const size = document.createElement("span");
    size.className = "file-size";
    size.textContent = `${(7 + index * 1.1).toFixed(1)} MB`;

    const progress = document.createElement("div");
    progress.className = "file-progress";

    const progressFillNode = document.createElement("span");
    progressFillNode.className = "file-progress-fill";
    const progressWidth = normalizedState === "completed"
      ? 100
      : Math.max(14, Math.round(((index + 1) / totalFiles) * 100));
    progressFillNode.style.width = `${progressWidth}%`;

    const action = document.createElement("button");
    action.type = "button";
    action.className = `file-action ${normalizedState}`;
    action.disabled = true;
    action.textContent = normalizedState === "completed" ? "OK" : "SYNC";

    head.appendChild(label);
    head.appendChild(size);
    progress.appendChild(progressFillNode);
    track.appendChild(head);
    track.appendChild(progress);

    item.appendChild(thumb);
    item.appendChild(track);
    item.appendChild(action);
    fileList.appendChild(item);
  });
}

function renderError(job, normalizedState) {
  if (!job.error) {
    errorBox.classList.add("is-hidden");
    errorText.textContent = "";
    return;
  }

  errorBox.classList.remove("is-hidden");
  errorTitle.textContent = normalizedState === "completed" ? "Itens ignorados" : "Ruido no set";
  errorText.textContent = job.error.split("\n").slice(0, 6).join("\n");
}

function setPreparingState(message) {
  document.body.dataset.state = "processing";
  statusPill.textContent = STATUS_LABELS.queued;
  statusPill.className = "status-pill processing";
  emptyState.classList.remove("is-hidden");
  jobCard.classList.add("is-hidden");
  emptyCopy.textContent = message;
  jobsSummary.textContent = "Preparando a sessao e montando a fila inicial.";
  mascotCaption.textContent = '"O operador esta armando o set e checando o link recebido."';
  mascotMeterFill.style.width = `${meterWidth("processing", 18)}%`;
  updateStageReadouts({ total_items: 0, processed_items: 0, files: [] });
  setSubmitLoading(true);
}

function setStatus(job) {
  const total = job.total_items || 0;
  const done = job.processed_items || 0;
  const percent = total > 0 ? Math.min(100, Math.round((done / total) * 100)) : 0;
  const normalizedState = normalizeState(job.status);

  document.body.dataset.state = normalizedState;
  emptyState.classList.add("is-hidden");
  jobCard.classList.remove("is-hidden");

  statusTitle.textContent = job.title || "Processando audio";
  statusMessage.textContent = job.message || "";
  statusPill.textContent = STATUS_LABELS[job.status] || job.status;
  statusPill.className = `status-pill ${normalizedState}`;
  progressText.textContent = formatSummary(job, done, total);
  progressFill.style.width = `${percent}%`;
  mascotMeterFill.style.width = `${meterWidth(normalizedState, percent)}%`;
  mascotCaption.textContent = mascotLine(job, normalizedState);
  jobIdNode.textContent = `job ${job.id}`;
  failedCount.textContent = `${job.failed_items || 0} ignorado(s)`;
  jobsSummary.textContent = job.url;
  updateStageReadouts(job);
  downloadHelper.textContent = normalizedState === "completed"
    ? "Download liberado. O ZIP vem com todos os MP3 concluidos."
    : "O arquivo final aparece aqui quando o set terminar.";

  renderFiles(job, normalizedState);
  renderError(job, normalizedState);

  if (job.download_url) {
    downloadLink.href = job.download_url;
    downloadLink.classList.remove("is-hidden");
  } else {
    downloadLink.classList.add("is-hidden");
  }
}

function setIdleState(message) {
  document.body.dataset.state = "idle";
  statusPill.textContent = STATUS_LABELS.idle;
  statusPill.className = "status-pill idle";
  emptyState.classList.remove("is-hidden");
  jobCard.classList.add("is-hidden");
  emptyCopy.textContent = message;
  jobsSummary.textContent = "O painel esta limpo. Cole um link para abrir o proximo set.";
  mascotCaption.textContent = mascotLine({}, "idle");
  mascotMeterFill.style.width = `${meterWidth("idle", 0)}%`;
  updateStageReadouts({ total_items: 0, processed_items: 0, files: [] });
  setSubmitLoading(false);
}

async function fetchStatus(jobId) {
  const response = await fetch(`/jobs/${jobId}/status`);
  const payload = await response.json();

  if (!response.ok) {
    throw new Error(payload.error || "Falha ao consultar status.");
  }

  return payload;
}

function schedulePolling(jobId) {
  if (pollTimer) {
    window.clearTimeout(pollTimer);
  }

  const tick = async () => {
    try {
      const job = await fetchStatus(jobId);
      setStatus(job);

      if (job.status === "completed" || job.status === "failed") {
        setSubmitLoading(false);
        return;
      }

      pollTimer = window.setTimeout(tick, 2000);
    } catch (error) {
      setIdleState(error.message);
    }
  };

  tick();
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();

  const url = urlInput.value.trim();
  if (!url) {
    setIdleState("Informe uma URL valida para acender o painel.");
    return;
  }

  setPreparingState("Criando job e preparando o set...");

  try {
    const response = await fetch("/jobs", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({ url }),
    });

    const payload = await response.json();

    if (!response.ok) {
      throw new Error(payload.error || "Falha ao criar job.");
    }

    activeJobId = payload.id;
    setStatus(payload);
    schedulePolling(activeJobId);
  } catch (error) {
    setIdleState(error.message);
  }
});

setIdleState("O espaco esta pronto para receber um video unico ou uma playlist completa.");
