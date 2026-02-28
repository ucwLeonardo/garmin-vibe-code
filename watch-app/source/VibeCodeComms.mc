using Toybox.Application;
using Toybox.Attention;
using Toybox.Communications;
using Toybox.WatchUi;

module VibeCodeComms {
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

        var id = data.get("id") as String;
        var toolName = data.get("tool_name") as String;
        var summary = data.get("summary") as String;

        if (id == null || toolName == null) {
            return;
        }

        // Find the view and show the prompt
        var app = Application.getApp() as VibeCodeApp;
        var view = WatchUi.getCurrentView() as VibeCodeView;
        if (view != null && view has :showPrompt) {
            // Only alert if this is a new prompt (not already displayed)
            if (!view.promptId.equals(id)) {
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
            view.showPrompt(id, toolName, summary != null ? summary : "");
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

    function onRespondResponse(responseCode as Number, data as Dictionary or Null) as Void {
        // Response sent — nothing to do. View already shows confirmation.
    }
}
