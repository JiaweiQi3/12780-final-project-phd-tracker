FROM python:3.12-slim

WORKDIR /app

# Install the packages first, so Docker can reuse this layer when only the code changes.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8000

# The sample data is loaded when the container starts, not when the image is built,
# so its dates are counted from the day the site is run. load_sample_data does
# nothing if the data is already there.
CMD ["sh", "-c", "python manage.py migrate && python manage.py load_sample_data && exec python manage.py runserver 0.0.0.0:8000"]
