# Limitations

- This experiment demonstrates application-level mitigation (catching RequestEntityTooLarge and returning 413). It does not prevent OS-level resource exhaustion or denial-of-service attacks.
- Worker-level crashes caused by machine-level OOM or malicious large uploads that bypass content-length checks may still affect system stability.
- It is recommended to enforce size limits at the reverse proxy (Nginx), load balancer, or API gateway, and to configure worker process resource limits and circuit breakers in production.
