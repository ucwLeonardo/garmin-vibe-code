using Toybox.Application;
using Toybox.Attention;
using Toybox.Communications;
using Toybox.WatchUi;

module VibeCodeComms {
    // Track the last displayed prompt ID to detect genuinely new prompts
    var lastAlertedId as String = "";

    function getServerUrl() as String {
        return Application.Properties.getValue("serverUrl") as String;
    }

    function getAuthToken() as String {
        return Application.Properties.getValue("authToken") as String;
    }

    function pollForPending() as Void {
        var url = getServerUrl() + "/api/pending";
        var options = {
            :method => Communications.HTTP_REQUEST_METHOD_GET,
            :headers => {
                "Authorization" => "Bearer " + getAuthToken()
            },
            :responseType => Communications.HTTP_RESPONSE_CONTENT_TYPE_JSON
        };
        Communications.makeWebRequest(url, null, options, method(:onPollResponse));
    }

    function onPollResponse(responseCode as Number, data as Dictionary or Null) as Void {
        if (responseCode != 200 || data == null) {
            return;
        }

        var pending = data.get("pending");
        if (pending == null || !pending) {
            return;
        }

        var queue = data.get("queue") as Array<Dictionary>;
        if (queue == null || queue.size() == 0) {
            return;
        }

        // Alert only on genuinely new prompts (first item in queue changed)
        var firstId = (queue[0] as Dictionary).get("id") as String;
        if (firstId != null && !firstId.equals(lastAlertedId)) {
            lastAlertedId = firstId;
            // Strong vibration pattern: 500ms-200ms pause-500ms
            if (Attention has :vibrate) {
                Attention.vibrate([
                    new Attention.VibeProfile(100, 500),
                    new Attention.VibeProfile(0, 200),
                    new Attention.VibeProfile(100, 500)
                ]);
            }
            if (Attention has :playTone) {
                Attention.playTone(Attention.TONE_KEY);
            }
        }

        // Show the first prompt (user can cycle with MENU)
        var view = WatchUi.getCurrentView() as VibeCodeView;
        if (view != null && view has :showPrompt) {
            view.showPrompt(queue, 0);
        }
    }

    function sendResponse(promptId as String, decision as String) as Void {
        var url = getServerUrl() + "/api/respond";
        var payload = {
            "id" => promptId,
            "decision" => decision
        };
        var options = {
            :method => Communications.HTTP_REQUEST_METHOD_POST,
            :headers => {
                "Content-Type" => "application/json",
                "Authorization" => "Bearer " + getAuthToken()
            },
            :responseType => Communications.HTTP_RESPONSE_CONTENT_TYPE_JSON
        };
        Communications.makeWebRequest(url, payload, options, method(:onRespondResponse));
    }

    function sendSelectionResponse(promptId as String, selectedLabel as String) as Void {
        var url = getServerUrl() + "/api/respond";
        var payload = {
            "id" => promptId,
            "decision" => "allow",
            "selected_option" => selectedLabel
        };
        var options = {
            :method => Communications.HTTP_REQUEST_METHOD_POST,
            :headers => {
                "Content-Type" => "application/json",
                "Authorization" => "Bearer " + getAuthToken()
            },
            :responseType => Communications.HTTP_RESPONSE_CONTENT_TYPE_JSON
        };
        Communications.makeWebRequest(url, payload, options, method(:onRespondResponse));
    }

    function sendKeystroke(action as String) as Void {
        var url = getServerUrl() + "/api/keystroke";
        var payload = {
            "action" => action
        };
        var options = {
            :method => Communications.HTTP_REQUEST_METHOD_POST,
            :headers => {
                "Content-Type" => "application/json",
                "Authorization" => "Bearer " + getAuthToken()
            },
            :responseType => Communications.HTTP_RESPONSE_CONTENT_TYPE_JSON
        };
        Communications.makeWebRequest(url, payload, options, method(:onKeystrokeResponse));
    }

    function onRespondResponse(responseCode as Number, data as Dictionary or Null) as Void {
        // Response sent — nothing to do. View already shows confirmation.
    }

    function onKeystrokeResponse(responseCode as Number, data as Dictionary or Null) as Void {
        // Keystroke sent — nothing to do.
    }
}
