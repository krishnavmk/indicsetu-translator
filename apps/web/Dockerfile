# Build static console
FROM node:22-alpine AS build
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
# ARG VITE_API_BASE=https://api.indicsetu.com
ARG VITE_API_BASE=https://api.indicsetu.krishiora.com
ARG VITE_RAZORPAY_KEY=
ENV VITE_API_BASE=$VITE_API_BASE
ENV VITE_RAZORPAY_KEY=$VITE_RAZORPAY_KEY
RUN npm run build

# Serve with nginx
FROM nginx:1.30.9-alpine@sha256:83cc137be6094da4a311e2882a048eb15d463ff06250f4c05dd611d27468bdce
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/dist /usr/share/nginx/html
EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]
