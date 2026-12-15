import {
	IHookFunctions,
	IWebhookFunctions,
	IWebhookResponseData,
	INodeType,
	INodeTypeDescription,
} from 'n8n-workflow';

export class ChatbotTrigger implements INodeType {
	description: INodeTypeDescription = {
		displayName: 'Chatbot Trigger',
		name: 'chatbotTrigger',
		icon: 'file:chatbot.svg',
		group: ['trigger'],
		version: 1,
		description: 'Triggers when a new chatbot event occurs',
		defaults: {
			name: 'Chatbot Trigger',
		},
		inputs: [],
		outputs: ['main'],
		credentials: [
			{
				name: 'chatbotApi',
				required: true,
			},
		],
		webhooks: [
			{
				name: 'default',
				httpMethod: 'POST',
				responseMode: 'onReceived',
				path: 'webhook',
			},
		],
		properties: [
			{
				displayName: 'Events',
				name: 'events',
				type: 'multiOptions',
				options: [
					{
						name: 'Message Received',
						value: 'message.received',
						description: 'Triggered when a customer sends a message',
					},
					{
						name: 'Conversation Created',
						value: 'conversation.created',
						description: 'Triggered when a new conversation starts',
					},
					{
						name: 'Conversation Escalated',
						value: 'conversation.escalated',
						description: 'Triggered when AI escalates to staff',
					},
					{
						name: 'Conversation Resolved',
						value: 'conversation.resolved',
						description: 'Triggered when a conversation is resolved',
					},
				],
				default: ['message.received'],
				required: true,
				description: 'The events to listen for',
			},
		],
	};

	webhookMethods = {
		default: {
			async checkExists(this: IHookFunctions): Promise<boolean> {
				return false;
			},
			async create(this: IHookFunctions): Promise<boolean> {
				const webhookUrl = this.getNodeWebhookUrl('default');
				const events = this.getNodeParameter('events') as string[];
				const credentials = await this.getCredentials('chatbotApi');

				// Register webhook with Chatbot API
				const options = {
					method: 'POST',
					uri: `${credentials.apiUrl}/api/v1/webhooks/n8n`,
					body: {
						url: webhookUrl,
						events,
					},
					json: true,
					headers: {
						Authorization: `Bearer ${credentials.apiToken}`,
					},
				};

				await this.helpers.request(options);
				return true;
			},
			async delete(this: IHookFunctions): Promise<boolean> {
				const webhookUrl = this.getNodeWebhookUrl('default');
				const credentials = await this.getCredentials('chatbotApi');

				// Delete webhook from Chatbot API
				const options = {
					method: 'DELETE',
					uri: `${credentials.apiUrl}/api/v1/webhooks/n8n`,
					body: {
						url: webhookUrl,
					},
					json: true,
					headers: {
						Authorization: `Bearer ${credentials.apiToken}`,
					},
				};

				await this.helpers.request(options);
				return true;
			},
		},
	};

	async webhook(this: IWebhookFunctions): Promise<IWebhookResponseData> {
		const bodyData = this.getBodyData();
		const events = this.getNodeParameter('events') as string[];

		// Check if the event is one we're listening for
		const eventType = bodyData.event as string;
		if (!events.includes(eventType)) {
			return {
				workflowData: [],
			};
		}

		return {
			workflowData: [this.helpers.returnJsonArray(bodyData)],
		};
	}
}
