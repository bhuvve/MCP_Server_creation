# SQLite Multi-DB FastMCP Server

This project creates two SQLite databases and exposes them through a FastMCP HTTP server.

## What Is Included

- `bookstore.db` with 5 related tables: `authors`, `books`, `customers`, `orders`, `order_items`
- `logistics.db` with 5 related tables: `warehouses`, `products`, `inventory`, `carriers`, `shipments`
- FastMCP tools to list databases, list tables, inspect schemas, read table rows, and run sample joined queries
- Python client example for calling the MCP server over HTTP

## Tools

- `list_databases`
- `list_tables`
- `describe_table`
- `show_table_data`
- `search_books`
- `bookstore_order_summary`
- `logistics_low_stock`
- `shipment_status`

## Run Locally

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python create_databases.py
python server.py
```

On Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python create_databases.py
python server.py
```

Local MCP endpoint:

```text
http://127.0.0.1:8000/mcp
```

Health check:

```text
http://127.0.0.1:8000/health
```

## Test With Python Client

```bash
python client_example.py
```

## Ask With LangChain + OpenAI

Create `.env` from the example file, then add your real OpenAI key:

```bash
cp .env.example .env
```

On Windows CMD:

```bat
copy .env.example .env
```

The file should contain:

```env
OPENAI_API_KEY=your_api_key_here
OPENAI_MODEL=gpt-5.5
MCP_URL=http://127.0.0.1:8000/mcp
```

Install the client dependencies:

```bash
pip install -r requirements.txt
```

Start the MCP server in one terminal:

```bash
python server.py
```

Ask the LangChain agent a question in another terminal:

```bash
python client_example.py "Which bookstore customers have sample rows?"
```

Or run it interactively:

```bash
python client_example.py
```

If you are using a Cloudflare quick tunnel, set `MCP_URL` to your public tunnel endpoint with `/mcp` at the end:

```env
MCP_URL=https://your-random-name.trycloudflare.com/mcp
```

For a remote server:

```bash
export MCP_URL="http://<EC2_PUBLIC_IPV4>:8000/mcp"
python client_example.py
```

On Windows PowerShell:

```powershell
$env:MCP_URL = "http://<EC2_PUBLIC_IPV4>:8000/mcp"
python client_example.py
```

## Deploy On EC2

Launch an Ubuntu EC2 instance, then SSH into it.

```bash
ssh -i your-key.pem ubuntu@<EC2_PUBLIC_IPV4>
```

Install Python and clone this branch:

```bash
sudo apt update
sudo apt install -y python3 python3-venv python3-pip git

git clone -b sqlite-fastmcp-ec2 https://github.com/bhuvve/MCP_Server_creation.git
cd MCP_Server_creation

python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python create_databases.py
```

Run the server:

```bash
MCP_HOST=0.0.0.0 MCP_PORT=8000 python server.py
```

Your public MCP endpoint will be:

```text
http://<EC2_PUBLIC_IPV4>:8000/mcp
```

Your health check will be:

```text
http://<EC2_PUBLIC_IPV4>:8000/health
```

## EC2 Security Group

Add an inbound rule:

- Type: Custom TCP
- Port: `8000`
- Source: your IP for testing, or `0.0.0.0/0` for a public demo

For production, use HTTPS through nginx or an AWS load balancer and add authentication.

## Run As A Linux Service

Create a systemd service:

```bash
sudo nano /etc/systemd/system/sqlite-mcp.service
```

Paste this, replacing `ubuntu` and the path if needed:

```ini
[Unit]
Description=SQLite FastMCP HTTP Server
After=network.target

[Service]
User=ubuntu
WorkingDirectory=/home/ubuntu/MCP_Server_creation
Environment=MCP_HOST=0.0.0.0
Environment=MCP_PORT=8000
ExecStart=/home/ubuntu/MCP_Server_creation/.venv/bin/python /home/ubuntu/MCP_Server_creation/server.py
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```

Start it:

```bash
sudo systemctl daemon-reload
sudo systemctl enable sqlite-mcp
sudo systemctl start sqlite-mcp
sudo systemctl status sqlite-mcp
```

View logs:

```bash
journalctl -u sqlite-mcp -f
```

## Notes

- The server uses FastMCP HTTP transport and listens on `/mcp`.
- The included SQLite files are dummy data. You can regenerate them with `python create_databases.py`.
- If your EC2 public IP changes after restart, attach an Elastic IP for a stable endpoint.
