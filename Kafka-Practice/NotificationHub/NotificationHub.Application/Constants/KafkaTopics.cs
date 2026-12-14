using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using System.Threading.Tasks;

namespace NotificationHub.Application.Constants
{
    public static class KafkaTopics
    {
        public const string NotificationRequested = "notification-requested";
        public const string NotificationRetry =
        "notification-retry";
        public const string NotificationDeadLetter =
        "notification-dead-letter";
    }
}
