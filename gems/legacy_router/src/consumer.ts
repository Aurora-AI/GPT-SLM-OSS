import { Kafka } from "kafkajs";
import axios from "axios";
import dotenv from "dotenv";

dotenv.config();

const brokers = (process.env.KAFKA_BROKERS || "localhost:9092").split(",");
const legacyBase = process.env.LEGACY_BASE_URL || "http://localhost:8000";

const kafka = new Kafka({ brokers });
const consumer = kafka.consumer({ groupId: "gem-legacy-router-group" });
const producer = kafka.producer();

async function start() {
  await consumer.connect();
  await producer.connect();

  await consumer.subscribe({ topic: "gem.command.legacy_router", fromBeginning: true });

  await consumer.run({
    eachMessage: async ({ message }) => {
      const key = message.key?.toString();
      const value = message.value?.toString();
      console.log("legacy command received", { key, value });

      // forward to legacy FastAPI
      try {
        const resp = await axios.post(`${legacyBase}/invoke`, JSON.parse(value || "{}"));
        const result = { key, status: resp.status, data: resp.data };
        await producer.send({ topic: "gem.result.legacy_router", messages: [{ key: key || "", value: JSON.stringify(result) }] });
        console.log("Published gem.result.legacy_router", result);
      } catch (err) {
        console.error("Error calling legacy API", err);
      }
    },
  });
}

start().catch((e) => {
  console.error(e);
  process.exit(1);
});
