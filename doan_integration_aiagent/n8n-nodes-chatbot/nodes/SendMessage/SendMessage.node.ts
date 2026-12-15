import {
	IExecuteFunctions,
	INodeExecutionData,
	INodeType,
	INodeTypeDescription,
} from 'n8n-workflow';

export class SendMessage implements INodeType {
	description: INodeTypeDescription = {
		displayName: 'Send Message',
		name: 'sendMessage',
		icon: 'file:chatbot.svg',
		group: ['transform'],
		version: 1,
		description: 'Send a message in a chatbot conversation',
		defaults: {
			name: 'Send Message',
		},
		inputs: ['main'],
		outputs: ['main'],
		credentials: [
			{
				name: 'chatbotApi',
				required: true,
			},
		],
		properties: [
			{
				displayName: 'Conversation ID',
				name: 'conversationId',
				type: 'string',
				default: '',
				required: true,
				description: 'The ID of the conversation',
			},
			{
				displayName: 'Message',
				name: 'message',
				type: 'string',
				typeOptions: {
					rows: 4,
				},
				default: '',
				required: true,
				description: 'The message content to send',
			},
			{
				displayName: 'Sender',
				name: 'sender',
				type: 'options',
				options: [
					{
						name: 'AI',
						value: 'ai',
					},
					{
						name: 'Staff',
						value: 'staff',
					},
				],
				default: 'ai',
				description: 'Who is sending the message',
			},
		],
	};

	async execute(this: IExecuteFunctions): Promise<INodeExecutionData[][]> {
		const items = this.getInputData();
		const returnData: INodeExecutionData[] = [];
		const credentials = await this.getCredentials('chatbotApi');

		for (let i = 0; i < items.length; i++) {
			const conversationId = this.getNodeParameter('conversationId', i) as string;
			const message = this.getNodeParameter('message', i) as string;
			const sender = this.getNodeParameter('sender', i) as string;

			const options = {
				method: 'POST',
				uri: `${credentials.apiUrl}/api/v1/conversations/${conversationId}/messages`,
				body: {
					content: message,
					sender: sender,
				},
				json: true,
				headers: {
					Authorization: `Bearer ${credentials.apiToken}`,
				},
			};

			const response = await this.helpers.request(options);

			returnData.push({
				json: response,
				pairedItem: { item: i },
			});
		}

		return [returnData];
	}
}
