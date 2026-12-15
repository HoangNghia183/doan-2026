import {
	IExecuteFunctions,
	INodeExecutionData,
	INodeType,
	INodeTypeDescription,
} from 'n8n-workflow';

export class GetConversation implements INodeType {
	description: INodeTypeDescription = {
		displayName: 'Get Conversation',
		name: 'getConversation',
		icon: 'file:chatbot.svg',
		group: ['transform'],
		version: 1,
		description: 'Get conversation details and message history',
		defaults: {
			name: 'Get Conversation',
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
				description: 'The ID of the conversation to retrieve',
			},
			{
				displayName: 'Include Messages',
				name: 'includeMessages',
				type: 'boolean',
				default: true,
				description: 'Whether to include message history',
			},
			{
				displayName: 'Message Limit',
				name: 'messageLimit',
				type: 'number',
				displayOptions: {
					show: {
						includeMessages: [true],
					},
				},
				default: 50,
				description: 'Maximum number of messages to retrieve',
			},
		],
	};

	async execute(this: IExecuteFunctions): Promise<INodeExecutionData[][]> {
		const items = this.getInputData();
		const returnData: INodeExecutionData[] = [];
		const credentials = await this.getCredentials('chatbotApi');

		for (let i = 0; i < items.length; i++) {
			const conversationId = this.getNodeParameter('conversationId', i) as string;
			const includeMessages = this.getNodeParameter('includeMessages', i) as boolean;
			const messageLimit = this.getNodeParameter('messageLimit', i, 50) as number;

			const queryParams = new URLSearchParams();
			if (includeMessages) {
				queryParams.append('include_messages', 'true');
				queryParams.append('limit', messageLimit.toString());
			}

			const options = {
				method: 'GET',
				uri: `${credentials.apiUrl}/api/v1/conversations/${conversationId}?${queryParams}`,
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
