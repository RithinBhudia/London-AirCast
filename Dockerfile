
# use Python
FROM python:3.11-slim


WORKDIR /app


# copy the python dependencies
COPY requirements.txt .

# install dependencies
RUN pip install --no-cache-dir -r requirements.txt

# copy project files
COPY . .


# streamlit port
EXPOSE 8501

# Start Aircast
CMD ["streamlit", "run", "app.py", \
     "--server.address=0.0.0.0", \
     "--server.port=8501", \
     "--server.headless=true"]