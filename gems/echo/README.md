# Gem Echo

Producer/consumer pair for the gem.echo loop used in Router integration testing.

Usage:

```bash
export KAFKA_BROKERS=localhost:9092
npm ci
npm run dev  # runs the consumer
npm run produce  # publishes one sample command
```
