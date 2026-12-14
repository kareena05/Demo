using Confluent.Kafka;
using NotificationHub.Application.Interfaces;
using NotificationHub.Infrastructure.Configuration;
using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using System.Text.Json;
using System.Threading.Tasks;

namespace NotificationHub.Infrastructure.Messaging
{
    public class KafkaProducer : IKafkaProducer
    {
        private readonly IProducer<string, string> _producer;

        public KafkaProducer(KafkaSettings settings)
        {
            var config = new ProducerConfig
            {
                BootstrapServers = settings.BootstrapServers,
                Acks = Acks.All,
                EnableIdempotence = true,
                MessageSendMaxRetries = 5,
                RetryBackoffMs = 1000,
                MessageTimeoutMs = 30000,
                BatchSize = 16384,
                LingerMs = 100,
                //Debug = "msg,broker,protocol"
                Debug = "msg,broker,protocol" //less noisy
            };

            _producer = new ProducerBuilder<string, string>(config)
                 .SetLogHandler((_, log) =>
                 {
                     Console.WriteLine(
                         $"Kafka [{log.Level}] {log.Name}: {log.Message}");
                 })
                .Build();
        }

        public async Task PublishAsync<T>(
            string topic,
            T message,
            string key,
            CancellationToken cancellationToken = default)
        {
            try
            {

           

            var json = JsonSerializer.Serialize(message);

            var result = await _producer.ProduceAsync(
                topic,
                new Message<string, string>
                {
                    Key = key,
                    Value = json
                },
                cancellationToken);
                Console.WriteLine(
      $"Kafka message delivered to {result.TopicPartitionOffset}");
            }
            catch(Exception ex)
            {
                Console.WriteLine(ex.Message);
                throw;
            }
        }
    }
}
