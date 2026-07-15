CloudCopilot production deployment

Architecture:

  Browser
    -> HTTPS 8443 / Nginx / Basic Auth
    -> 127.0.0.1:8000 / Gunicorn
    -> Flask + RAG service
    -> OpenAI-compatible Responses API

Server paths:

  Project: /opt/cloudcopilot
  Environment: /opt/cloudcopilot/.env
  Virtual environment: /opt/cloudcopilot/.venv
  systemd service: cloudcopilot.service

Common operations:

  systemctl is-active cloudcopilot.service
  systemctl restart cloudcopilot.service
  journalctl -u cloudcopilot --since "15 minutes ago" --no-pager
  nginx -t
  nginx -s reload

Public entry:

  https://134.175.123.100:8443

WordPress continues to use ports 80 and 443. CloudCopilot has no public 8080
listener. Gunicorn only listens on 127.0.0.1:8000.

Certificate:

  Current certificate files are managed by the existing server panel. After
  manual renewal, validate and reload Nginx with:

  nginx -t && nginx -s reload

Secrets:

  Never include the real .env or API key in an upload, archive, screenshot,
  Git commit, or support message.
