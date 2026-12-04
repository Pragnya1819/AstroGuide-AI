
const chatArea = document.getElementById("chatArea");
const userInput = document.getElementById("userInput");
const welcome = document.getElementById("welcome");

// Display messages
function addMessage(message, sender) {

    const messageDiv = document.createElement("div");

    messageDiv.classList.add("message");

    if (sender === "user") {
        messageDiv.classList.add("user-message");
    } else {
        messageDiv.classList.add("bot-message");
    }

    messageDiv.textContent = message;

    chatArea.appendChild(messageDiv);

    chatArea.scrollTop = chatArea.scrollHeight;
}


// Send message to backend
async function sendMessage() {

    const message = userInput.value.trim();

    if (message === "") return;

    welcome.style.display = "none";

    addMessage(message, "user");

    userInput.value = "";

    const loading = document.createElement("div");

    loading.className = "message bot-message";

    loading.textContent = "AstroGuide AI is thinking... ✨";

    chatArea.appendChild(loading);

    chatArea.scrollTop = chatArea.scrollHeight;

    try {

        const response = await fetch("/chat", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                message: message
            })
        });

        const data = await response.json();

        loading.remove();

        if (!response.ok) {
            throw new Error(data.response || "Something went wrong");
        }

        addMessage(data.response, "bot");

    } catch (error) {

        loading.remove();

        addMessage(
            "Sorry! Something went wrong. Please try again.",
            "bot"
        );

        console.error("Chat Error:", error);
    }
}


// Send message when Enter is pressed
userInput.addEventListener("keydown", function(event) {

    if (event.key === "Enter") {
        sendMessage();
    }

});


// Suggested questions
function suggestQuestion(question) {

    userInput.value = question;

    sendMessage();
}


// Start a completely new chat
async function newChat() {

    try {

        const response = await fetch("/reset", {
            method: "POST"
        });

        if (!response.ok) {
            throw new Error("Unable to reset chat");
        }

        chatArea.innerHTML = "";

        welcome.style.display = "block";

        userInput.value = "";

    } catch (error) {

        console.error("Reset Error:", error);

        addMessage(
            "Unable to start a new chat. Please try again.",
            "bot"
        );
    }
}


// Start birth chart generation
function startChart() {

    userInput.value = "I want to generate my personal birth chart.";

    sendMessage();
}
