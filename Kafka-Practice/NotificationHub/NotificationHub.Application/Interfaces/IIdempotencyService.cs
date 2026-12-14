using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using System.Threading.Tasks;

namespace NotificationHub.Application.Interfaces
{
    public interface IIdempotencyService
    {
        Task<bool> IsProcessedAsync(
            Guid notificationId);

        Task MarkProcessedAsync(
            Guid notificationId,
            TimeSpan expiry);
    }
}
