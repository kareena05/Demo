using Confluent.Kafka;
using NotificationHub.Application.Events;
using NotificationHub.SmsWorker.Configuration;
using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using System.Text.Json;
using System.Threading.Tasks;

namespace NotificationHub.SmsWorker.Messaging
{
    public class KafkaConsumer
    {
        private readonly KafkaSettings _settings;

        public KafkaConsumer(KafkaSettings settings)
        {
            _settings = settings;
        }

        public async Task StartAsync(CancellationToken cancellationToken)
        {
            var config = new ConsumerConfig
            {
                BootstrapServers = _settings.BootstrapServers,

                GroupId = _settings.GroupId,

                AutoOffsetReset = AutoOffsetReset.Earliest,

                EnableAutoCommit = false,
                // Debug = "consumer,cgrp,topic"
            };

            using var consumer =
    new ConsumerBuilder<Ignore, string>(config)
        .SetPartitionsAssignedHandler((c, partitions) =>
        {
            Console.WriteLine(
                $"Partitions assigned: {string.Join(", ", partitions)}");

            //return partitions;
        })
        .SetPartitionsRevokedHandler((c, partitions) =>
        {
            Console.WriteLine(
                $"Partitions revoked: {string.Join(", ", partitions)}");
        })
        .Build();


            consumer.Subscribe("notification-requested");

            Console.WriteLine("SMS Worker started.");
            Console.WriteLine("Waiting for messages...");

            try
            {
                while (!cancellationToken.IsCancellationRequested)
                {
                    var result = consumer.Consume(cancellationToken);

                    Console.WriteLine();
                    Console.WriteLine("Message received!");

                    //Console.WriteLine(
                    //    $"Topic: {result.Topic}");

                    Console.WriteLine(
                        $"Partition: {result.Partition}");

                    Console.WriteLine(
                        $"Offset: {result.Offset}");

                    var notification =
                        JsonSerializer.Deserialize<NotificationRequestedEvent>(
                            result.Message.Value);

                    //Console.WriteLine(
                    //    $"NotificationId: {notification?.NotificationId}");
                    Console.WriteLine(
                             $"Processing: {notification?.NotificationId} User name: {notification.UserName}  Subject: {notification.Subject}");
                    //Console.WriteLine(
                    //    $"Subject: {notification?.Subject}");

                    Console.WriteLine(
                        $"Message: {notification?.Message}");

                    consumer.Commit(result);
                }
            }
            catch (OperationCanceledException)
            {
                consumer.Close();
            }
        }
    }
}
