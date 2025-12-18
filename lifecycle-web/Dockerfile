FROM node:18-alpine

WORKDIR /app

# Install dependencies
COPY package.json package-lock.json* ./
RUN npm install

# Copy source
COPY . .

# Build Next.js app
RUN npm run build

# Expose Port
EXPOSE 3000

# Start App
CMD ["npm", "start"]
