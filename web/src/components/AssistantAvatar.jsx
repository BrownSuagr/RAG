import aiLogoUrl from '../assets/ai_logo.svg';

export default function AssistantAvatar() {
  return (
    <div className="avatar avatar-ai" aria-hidden>
      <img src={aiLogoUrl} alt="" className="avatar-ai-img" width={30} height={30} />
    </div>
  );
}