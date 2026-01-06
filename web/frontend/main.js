const API_BASE = "http://localhost:8000"; // deploy 後改成你的 backend URL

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
    const res = await fetch(`${API_BASE}/analyze`, {
      method: "POST",
      body: formData,
    });

    if (!res.ok) {
      throw new Error(await res.text());
    }

    // Handle Server-Sent Events
    const reader = res.body.getReader();
    const decoder = new TextDecoder();
    let buffer = "";

    while (true) {
      const { done, value } = await reader.read();
      if (done) break;

      buffer += decoder.decode(value, { stream: true });
      
      // SSE format: "data: {json}\n\n" - events are separated by double newlines
      const events = buffer.split("\n\n");
      // Keep the last incomplete event in buffer
      buffer = events.pop() || "";

      for (const event of events) {
        if (!event.trim()) continue;
        
        // Find data line
        const lines = event.split("\n");
        for (const line of lines) {
          if (line.startsWith("data: ")) {
            try {
              const jsonStr = line.slice(6).trim();
              if (!jsonStr) continue;
              
              const data = JSON.parse(jsonStr);
              
              if (data.type === "progress") {
                // Add progress message
                const p = document.createElement("p");
                p.textContent = data.message;
                progressDiv.appendChild(p);
              } else if (data.type === "clear") {
                // Clear progress messages
                progressDiv.innerHTML = "";
              } else if (data.type === "complete") {
                // Show completion message
                statusDiv.innerText = data.message;
                
                // Show download links
                for (const [key, url] of Object.entries(data.downloads)) {
                  const li = document.createElement("li");
                  const a = document.createElement("a");
                  a.href = `${API_BASE}${url}`;
                  a.innerText = `Download ${key}`;
                  a.target = "_blank";
                  li.appendChild(a);
                  downloadList.appendChild(li);
                }
                
                resultsDiv.classList.remove("hidden");
              } else if (data.type === "error") {
                statusDiv.innerText = "Error: " + data.message;
              }
            } catch (e) {
              console.error("Failed to parse SSE data:", e, "Raw line:", line);
            }
          }
        }
      }
    }

  } catch (err) {
    statusDiv.innerText = "Error: " + err.message;
  }
};
