using NotificationHub.Application.Interfaces;
using StackExchange.Redis;
using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using System.Threading.Tasks;

namespace NotificationHub.Infrastructure.Redis
{
    public class RedisIdempotencyService : IIdempotencyService
    {
        private readonly IConnectionMultiplexer _redis;

        public RedisIdempotencyService(
            IConnectionMultiplexer redis)
        {
            _redis = redis;
        }

        public async Task<bool> IsProcessedAsync(
            Guid notificationId)
        {
            var db = _redis.GetDatabase();

            var key = $"notification:processed:{notificationId}";

            return await db.KeyExistsAsync(key);
        }

        public async Task MarkProcessedAsync(
            Guid notificationId,
            TimeSpan expiry)
        {
            var db = _redis.GetDatabase();

            var key = $"notification:processed:{notificationId}";

            await db.StringSetAsync(
                key,
                "true",
                expiry);
        }
    }
    }
