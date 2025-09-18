# AI Debate Full Stack App

A full-stack web application that enables users to engage in debates with an AI-powered system. Built with modern technologies for real-time interactions and intelligent responses.

## Features
- Real-time debate interface
- AI opponent with configurable difficulty
- User authentication and session management
- Debate history and analytics
- Responsive design for desktop and mobile

## Installation
1. Clone the repository: `git clone <repo-url>`
2. Install dependencies: `npm install` (for both frontend and backend)
3. Set up environment variables (see `.env.example`)
4. Run the app: `npm start`

## Usage
1. Register or log in.
2. Start a new debate by selecting a topic.
3. Engage in the debate; the AI will respond in real-time.
4. View debate summaries and statistics.

## Todos
- [ ] Implement advanced AI models for more nuanced responses
- [ ] Add user auth and rate limiting
- [ ] Add multiplayer debate mode
- [ ] Add session replay and archive view for logged in users
- [ ] Use LangChain for agent turn taking with a continue button
- [ ] Add AI judge orchestrator that runs the debate fully auto
- [ ] Stripe payment for pro tiers
- [ ] Dockerize
- [ ] Deploy to cloud platform (e.g., AWS, Heroku)