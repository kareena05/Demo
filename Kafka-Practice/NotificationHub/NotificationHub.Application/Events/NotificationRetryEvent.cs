using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using System.Threading.Tasks;

namespace NotificationHub.Application.Events
{
    public class NotificationRetryEvent
    {
        public NotificationRequestedEvent Notification { get; set; } = default!;

        public int RetryCount { get; set; }

        public DateTime FailedAt { get; set; }

        public string Error { get; set; } = default!;
    }
}
