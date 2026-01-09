const fileInput = document.getElementById("fileInput");
const analyzeBtn = document.getElementById("analyzeBtn");
const statusDiv = document.getElementById("status");
const progressDiv = document.getElementById("progress");
const resultsDiv = document.getElementById("results");
const downloadList = document.getElementById("downloadList");

analyzeBtn.onclick = async () => {
  if (!fileInput.files.length) {
    alert("Please select a .gp5 file");
    return;
  }

  const file = fileInput.files[0];

  statusDiv.innerText = "Uploading & analyzing...";
  progressDiv.innerHTML = "";
  resultsDiv.classList.add("hidden");
  downloadList.innerHTML = "";

  const formData = new FormData();
  formData.append("file", file);

  try {
    const res = await fetch("/analyze", {
      method: "POST",
      body: formData,
    });

    if (!res.ok) {
      throw new Error(await res.text());
    }

    // ===== SSE handling =====
    const reader = res.body.getReader();
    const decoder = new TextDecoder("utf-8");
    let buffer = "";

    while (true) {
      const { done, value } = await reader.read();
      if (done) break;

      buffer += decoder.decode(value, { stream: true });

      // SSE events separated by blank line
      const events = buffer.split("\n\n");
      buffer = events.pop() || "";

      for (const event of events) {
        if (!event.trim()) continue;

        const lines = event.split("\n");
        for (const line of lines) {
          if (!line.startsWith("data:")) continue;

          try {
            const jsonStr = line.replace("data:", "").trim();
            if (!jsonStr) continue;

            const data = JSON.parse(jsonStr);

            if (data.type === "progress") {
              const p = document.createElement("p");
              p.textContent = data.message;
              progressDiv.appendChild(p);
            }

            else if (data.type === "clear") {
              progressDiv.innerHTML = "";
            }

            else if (data.type === "complete") {
              statusDiv.innerText = data.message;

              for (const [key, url] of Object.entries(data.downloads)) {
                const li = document.createElement("li");
                const a = document.createElement("a");
                a.href = url;               // ← 相對路徑，關鍵
                a.innerText = `Download ${key}`;
                a.target = "_blank";
                li.appendChild(a);
                downloadList.appendChild(li);
              }

              resultsDiv.classList.remove("hidden");
            }

            else if (data.type === "error") {
              statusDiv.innerText = "Error: " + data.message;
            }

          } catch (e) {
            console.error("SSE parse error:", e, line);
          }
        }
      }
    }

  } catch (err) {
    statusDiv.innerText = "Error: " + err.message;
  }
};
