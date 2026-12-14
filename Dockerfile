# Start from a small Linux image that already has Python 3.12.
FROM python:3.12-slim

# All the following commands run inside /app in the container.
WORKDIR /app

# Install the Python packages first, so Docker can reuse this layer
# when only the project code changes.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy the project code into the container.
COPY . .

# Create the database and fill it with the fictional sample data,
# so the site has something to show as soon as the container starts.
RUN python manage.py migrate
RUN python manage.py load_sample_data

# The site listens on port 8000.
EXPOSE 8000

# Start the Django server when the container runs.
CMD ["python", "manage.py", "runserver", "0.0.0.0:8000"]
