/** Staff sign-in against Amazon Cognito, without any SDK. */
import { ApiError } from "./dom";

export interface Config { demo?: boolean; region?: string; client_id?: string }
export const config: Config = await fetch("/config.json").then((r) => r.json()).catch(() => ({}));

const KEY = "kirothon-kit-token";
export const token = () => sessionStorage.getItem(KEY) ?? "";
export const saveToken = (value: string) => sessionStorage.setItem(KEY, value);
export const signOut = () => sessionStorage.removeItem(KEY);

interface Answer { AuthenticationResult?: { IdToken: string }; ChallengeName?: string; Session?: string; __type?: string }

async function cognito(action: string, body: object): Promise<Answer> {
  const response = await fetch(`https://cognito-idp.${config.region}.amazonaws.com/`, {
    method: "POST",
    headers: { "content-type": "application/x-amz-json-1.1", "x-amz-target": `AWSCognitoIdentityProviderService.${action}` },
    body: JSON.stringify({ ClientId: config.client_id, ...body }),
  }).catch(() => { throw new ApiError("unknown"); });
  const answer: Answer = await response.json();
  if (response.ok) return answer;
  if (/InvalidPassword/.test(answer.__type ?? "")) throw new ApiError("weak_password");
  throw new ApiError(/NotAuthorized|UserNotFound/.test(answer.__type ?? "") ? "wrong_password" : "unknown");
}

/** Resolves to a session id when the person must choose a new password first. */
export async function signIn(email: string, password: string): Promise<string | undefined> {
  const answer = await cognito("InitiateAuth", {
    AuthFlow: "USER_PASSWORD_AUTH", AuthParameters: { USERNAME: email, PASSWORD: password },
  });
  if (answer.ChallengeName === "NEW_PASSWORD_REQUIRED") return answer.Session;
  if (!answer.AuthenticationResult) throw new ApiError("unknown");
  saveToken(answer.AuthenticationResult.IdToken);
}

export async function newPassword(email: string, password: string, session: string) {
  const answer = await cognito("RespondToAuthChallenge", {
    ChallengeName: "NEW_PASSWORD_REQUIRED", Session: session, ChallengeResponses: { USERNAME: email, NEW_PASSWORD: password },
  });
  if (!answer.AuthenticationResult) throw new ApiError("unknown");
  saveToken(answer.AuthenticationResult.IdToken);
}
