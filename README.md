# Example server application in Python

This tutorial explains how to set up a simple HTTP server in Python to receive data from Efento Gateways and store it in a PostgreSQL database. The example uses Flask to process measurement data collected from Efento BLE loggers and heartbeat messages containing gateway diagnostic information.

The integration supports both Ethernet and LTE Gateways using the same API endpoints. Although this example uses Python and PostgreSQL, the same approach can be implemented using other programming languages and databases.

If you have any questions or encounter issues, please contact us at [help.efento.io](https://help.efento.io).

## Before you start

To follow this tutorial, you will need:

- **Python 3** – Required to run the example HTTP server.
- **Python IDE or code editor** – Such as Visual Studio Code, PyCharm or another editor that supports Python.
- **[PostgreSQL](https://www.postgresql.org/)** – Used to store measurements and gateway heartbeat messages. The pgAdmin tool is recommended for database configuration and management.
- **[Efento Gateway](https://getefento.com/product-categories/bluetooth-low-energy-gateways/)** – Ethernet or LTE version.
- **[Efento BLE loggers](https://getefento.com/technology/efento-bluetooth-low-energy-wireless-sensors/)** – Required to collect measurements that the gateway forwards to the server.

> [!NOTE]
> The commands in this tutorial are demonstrated on Windows. Some commands and file paths may differ depending on your operating system.

## PostgreSQL database setup

### 1. Create the database

Download and install [PostgreSQL](https://www.postgresql.org/download/) from the official website. During installation, set a password for the `postgres` database user and save it for later use.

Open **pgAdmin**, connect to your PostgreSQL server, then right-click **Databases** and select **Create → Database**.

Enter `efento_gateway` as the database name, leave `postgres` as the owner and click **Save**.

![Creating the efento_gateway database in pgAdmin](images/create-database-postgresql.png)

### 2. Create the measurements table

The `measurements` table stores data received from Efento BLE loggers through the Gateway. Each row represents a single measurement parameter, including the logger's serial number, measurement timestamp, battery status, signal strength, channel, type, value and status.

To create the table:

1. In pgAdmin, select the `efento_gateway` database.
2. Open **Tools → Query Tool**.
3. Enter the following SQL statement:

```sql
CREATE TABLE measurements (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    measured_at TEXT,
    serial_number TEXT,
    battery TEXT,
    signal INTEGER,
    channel INTEGER,
    type TEXT,
    value TEXT,
    status TEXT
);
```

4. Click **Execute (▶)** to run the query.

![Creating the measurements table in PostgreSQL using pgAdmin](images/creating-the-measurements-table-in-postgresql-using-pgadmin.png)

If the query executes successfully, PostgreSQL creates an empty `measurements` table that the Python server will use to store incoming data.

### 3. Create the heartbeats table

The `heartbeats` table stores diagnostic messages sent periodically by Efento Gateways. Each heartbeat is saved as a separate record, allowing the server to maintain a history of gateway status and operating information.

The complete heartbeat message is stored in JSONB format, which supports both Ethernet and LTE Gateways, including additional modem diagnostics available in LTE models.

To create the table:

1. In pgAdmin, select the `efento_gateway` database.
2. Open **Tools → Query Tool**.
3. Enter the following SQL statement:

```sql
CREATE TABLE heartbeats (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    received_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    gateway_mac TEXT,
    payload JSONB NOT NULL
);
```

4. Click **Execute (▶)** to run the query.

![Creating the heartbeats table in PostgreSQL using pgAdmin](images/creating-the-heartbeats-table-in-postgresql-using-pgadmin.png)

If the query executes successfully, PostgreSQL creates an empty `heartbeats` table. Each received heartbeat will be added as a new record, without overwriting previously stored messages.

## How it works

Efento Gateway collects measurement data from nearby Efento BLE loggers and sends it to the Python server using HTTP POST requests in JSON format. The Gateway also periodically sends heartbeat messages containing diagnostic and status information.

The Python application uses Flask to receive and process these requests and PostgreSQL to store the data.

When the server receives a request:

1. It parses the incoming JSON message.
2. It saves measurement parameters to the `measurements` table or the complete heartbeat message to the `heartbeats` table.
3. If the data is saved successfully, it returns **HTTP 201 Created**. For measurement requests, the response also includes the accepted `response_handle` values.
4. If a database error occurs, the server returns **HTTP 503 Service Unavailable**, allowing the Gateway to retry sending the data later.

![Flowchart of data processing and server responses in the Python application](images/flowchart-of-data-processing-and-server-responses-in-the-python-application.png)

## Python server setup

### Python dependencies

Before running the example HTTP server, install the following Python libraries:

- **[Flask](https://flask.palletsprojects.com/en/stable/)** – Handles incoming HTTP requests from Efento Gateways and sends responses.
- **[psycopg2-binary](https://www.psycopg.org/docs/)** – Connects the Python application to PostgreSQL and saves received data.
- **[python-dotenv](https://pypi.org/project/python-dotenv/)** – Loads database credentials and server settings from a local `.env` file.

Open a terminal and install the libraries using the following command:

```powershell
py -m pip install flask psycopg2-binary python-dotenv
```

> [!NOTE]
> The example uses the Windows Python launcher (`py`). On systems where Python is available through the `python` command, use `python -m pip` instead.
>
> The script also uses standard Python modules such as `json`, `os` and `pathlib`. These are included with Python and do not require separate installation.

### 1. Locate the example server files

The example Python server files are included in this repository. Clone or download the repository to your computer.

The project includes:

- `gateway_server.py` – Python application for receiving measurements and gateway heartbeat messages.
- `.env.example` – Example database and server configuration.
- `.gitignore` – Excludes local configuration files and other unnecessary files from version control.

Open the project directory on your computer. The following steps should be performed in this directory.

### 2. Configure the environment file

In the project directory, locate the `.env.example` file and create a copy named `.env`.

Open `.env` in a text editor and update the settings:

```dotenv
# PostgreSQL database configuration
DATABASE_HOST=localhost
DATABASE_PORT=5432
DATABASE_USER=postgres
DATABASE_PASSWORD=your_password_here
DATABASE_NAME=efento_gateway

# HTTP server configuration
SERVER_HOST=0.0.0.0
SERVER_PORT=5000
```

Replace `your_password_here` with the password configured during PostgreSQL installation. If your database connection settings differ, adjust them accordingly.

`SERVER_HOST` specifies the network interface on which the HTTP server listens. The value `0.0.0.0` allows the server to accept connections through its available network interfaces.

`SERVER_PORT` specifies the TCP port used by the server. In this example, the server listens on port `5000`. Make sure this port is permitted by your firewall.

The `.env` file contains local configuration and database credentials and should not be uploaded to a public repository.

### 3. Start the HTTP server

Open a terminal in the project directory containing `gateway_server.py` and the `.env` file.

Run the following command:

```powershell
py gateway_server.py
```

If the server starts successfully, the terminal should display output similar to:

```text
Starting Efento Gateway server on 0.0.0.0:5000
 * Serving Flask app 'gateway_server'
 * Running on http://127.0.0.1:5000
 * Running on http://192.168.120.207:5000
```

The IP addresses shown may differ depending on your network configuration.

Keep the terminal open while testing the integration. The Flask application must be running to receive measurements and heartbeat messages from the Gateway.

> [!NOTE]
> The example uses Flask's built-in development server over HTTP. It is intended for local testing and demonstration purposes, not production deployment.

## Gateway configuration

Efento Ethernet and LTE Gateways use the same API endpoints to send measurements and heartbeat messages, but their configuration methods differ.

The Ethernet Gateway can be configured through its web interface or the Efento mobile application. This tutorial demonstrates configuration through the web interface.

The LTE Gateway is configured using the Efento mobile application. The required server settings are described separately below.

### Ethernet Gateway configuration

#### 1. Open the Gateway configuration interface

Connect the Ethernet Gateway to your local network and make sure that the computer running the Python server is connected to the same network.

Open a web browser and enter the Gateway's IP address to access its configuration interface.

#### 2. Configure the server connection

In the Gateway web interface, go to **Settings → Server** and select **Custom settings** under **Connection to server**.

Configure the following settings:

| Setting | Value |
| --- | --- |
| Server address | IP address of the computer running the Python server |
| Server Port | `5000` |
| TLS | Disabled |
| Server API version | `API v4` |
| Token | `efento-gateway-test` |
| Synchronise with server | Enabled |
| Custom API endpoint | Enabled |
| Endpoint | `/api/v4/measurements` |
| Send heartbeat message | Enabled |
| Heartbeat endpoint | `/api/v2/gateways/heartbeat` |
| Heartbeat interval | `15` minutes |
| Custom Headers | Disabled |

Replace the server address with the actual IP address of the computer running the Python application. In this example, the address is `192.168.120.207`.

The token shown is a placeholder required by the Gateway configuration interface. The example Python server does not validate it.

The heartbeat interval determines how often the Gateway sends diagnostic messages. The default value of 15 minutes can be adjusted as needed.

> [!WARNING]
> When TLS is disabled, data is sent unencrypted. For production deployments, always upload your server certificate in the **CA Certificate** tab and enable encrypted HTTPS communication (**TLS – ON**).
>
> For development or demonstration purposes you may use a self-signed certificate.

Click **Save** to apply the settings.

![Ethernet Gateway server settings for the example Python application](images/ethernet-gateway-server-settings-for-the-example-python-application.png)

### LTE Gateway configuration

The Efento LTE Gateway is configured using the Efento mobile application.

For detailed instructions on configuring the LTE Gateway to communicate with a custom server, see [Configuration with a custom server](https://docs.efento.io/efento-gateways/lte-gateway/configuration-with-a-custom-server).

When configuring the Gateway, use the address and port of your Python server and the following API endpoints:

- **Measurements:** `/api/v4/measurements`
- **Heartbeat:** `/api/v2/gateways/heartbeat`

The server must be reachable over the LTE network. A private IP address on your local network will not normally be accessible through a standard cellular connection.

## Verify the integration

After configuring the Gateway, check that the Python server receives measurement data and heartbeat messages.

### 1. Check the server terminal

Make sure `gateway_server.py` is running and the Gateway is configured to communicate with your server.

When the Gateway sends data successfully, the terminal should display messages similar to the following:

```text
Saved heartbeat from gateway 28:2C:02:43:97:10.
192.168.120.44 - - [07/Dec/2026 12:51:03] "POST /api/v2/gateways/heartbeat HTTP/1.1" 201 -

Saved 62 measurement parameters from 40 measurements.
192.168.120.44 - - [07/Dec/2026 12:51:13] "POST /api/v4/measurements HTTP/1.1" 201 -
```

The HTTP status code `201` indicates that the server successfully processed the request and saved the received data in PostgreSQL.

The Gateway IP address, MAC address and number of measurements will vary depending on your setup.

Heartbeat messages are sent according to the interval configured in the Gateway. Measurements are sent when the Gateway synchronizes data with the server.

### 2. Check the measurements in PostgreSQL

Open **pgAdmin** and connect to the `efento_gateway` database.

Open **Tools → Query Tool** and execute the following SQL query:

```sql
SELECT * FROM measurements
ORDER BY id DESC
LIMIT 20;
```

The query displays the 20 most recently saved measurement parameters.

![Measurement data received from the Ethernet Gateway and stored in PostgreSQL](images/measurement-data-received-from-the-ethernet-gateway-and-stored-in-postgresql.png)

Each row contains the logger's serial number, measurement timestamp, battery status, signal strength, channel, parameter type, value and status.

A single measurement message can contain multiple parameters, such as temperature, humidity or ambient light. Each parameter is stored as a separate row in the `measurements` table.

If records appear in the query results, the Python server has successfully received and saved measurement data from the Gateway.

### 3. Check the heartbeats in PostgreSQL

Open **pgAdmin**, select the `efento_gateway` database and open **Tools → Query Tool**.

Execute the following SQL query:

```sql
SELECT * FROM heartbeats
ORDER BY received_at DESC
LIMIT 10;
```

The query displays the 10 most recently received heartbeat messages.

Each row contains:

- **received_at** – Date and time when the server received the heartbeat.
- **gateway_mac** – MAC address of the Gateway.
- **payload** – Complete heartbeat message stored in JSONB format, including gateway status and diagnostic information.

Each heartbeat is stored as a separate record, preserving the history of messages received from the Gateway.

![Gateway heartbeat messages stored in PostgreSQL](images/gateway-heartbeat-messages-stored-in-postgresql.png)

To inspect the diagnostic information, expand or view the JSON data in the `payload` column.

![Gateway payload column](images/gateway-payload-column.png)

If new records appear at the configured heartbeat interval, the Python server is successfully receiving and saving heartbeat messages.
