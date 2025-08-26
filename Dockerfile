# Use Nginx lightweight image
FROM nginx:alpine

# Copy pygbag build into Nginx's default html directory
COPY build/web /usr/share/nginx/html

# Copy custom Nginx configuration
COPY nginx.conf /etc/nginx/conf.d/default.conf

# Expose port 80
EXPOSE 80

# Start Nginx
CMD ["nginx", "-g", "daemon off;"]
