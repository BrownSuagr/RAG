import { marked } from 'marked';
import AssistantAvatar from './AssistantAvatar.jsx';

marked.setOptions({ breaks: true });

export default function MessageBubble({ message }) {
  const isUser = message.role === 'user';

  return (
    <div className={`message-row ${isUser ? 'is-user' : 'is-assistant'}`}>
      {!isUser && (
        <AssistantAvatar />
      )}
      <div className={`bubble ${isUser ? 'bubble-user' : 'bubble-assistant'}`}>
        {isUser ? (
          message.content
        ) : (
          <div
            className="markdown-body"
            dangerouslySetInnerHTML={{ __html: marked.parse(message.content || '') }}
          />
        )}
      </div>
    </div>
  );
}